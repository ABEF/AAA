# Lifetime claims across same-chain handoffs

Earnings endpoints now support reviewed [checkpoint3](EARNINGS_CHECKPOINTS.md#checkpoint3-across-replacement-contracts)
for exact accounting7 lineages. Every live peer/receipt/commitment remains checked;
only reviewed financial prefixes are seeded. Ordinary NFT balances, ownership,
claim-history and transaction preparation keep their existing raw-history paths.
No contract, automatic graph adoption or running service changes.

For the selected release use [V12 read settings](FRONTEND_API.md#fixed-artwork-v12)
and a [new matching history](EARNINGS_CHECKPOINTS.md#v12-checkpoint-and-restore).
Explicit mint3 requires Policy2 and canonical V12. Mint2 selects V10 and
default1 retains V9 for accounting7. Keep deployment, consumer and history
identities separate. No previous checkpoint, service or signing configuration
is upgraded by these sources.

The confirmed NFT endpoint returns lifetime LP and royalty claim totals
across the complete configured lineage of replacement deployments. These include
claims by every past/current NFT owner. Current funded balances still come only
from the active deployment; replay never changes or increases claimable rewards.

This implements the [read API task](../TODO.md#task-read-api) for the supported
same-chain handoff. It does not implement cross-chain consensus verification,
marketplace cutover or a hosted production indexer.

For accounting7/LP-allocation1/portfolio2, every configured predecessor must
explicitly use accounting7 and its complete helper/runtime graph, including the
fixed Rewards canonical companion. Each peer declares its own mint profile:
omitted/default1 authenticates V9, while explicit2 authenticates V10 and the
additional fixed mint helper/SeaDrop pins. The successor's flag is never inherited. Each peer also declares its own
`execution_price_version`: omitted/0 retains LP2, explicit1 requires that peer's
reviewed LP3/capability graph. A successor's execution flag is never inherited.
Compatible V10 peers may differ in this capability; matching canonical/accounting
semantics, exact runtime pins, original identity and retirement proof remain
mandatory.
This supports exact historical reader identities, not cross-schema migration;
current V10 contracts reject V9 handoff records/peers. Historical6/V8 stays separate;
its index/fraction state is not translated into exact7 trees. Historical accounting4/V5 requires 4 throughout; accounting3/V4 similarly requires
accounting3 predecessors. Older1/2 readers remain for compatible historical
lineages; changing a version cannot import another schema. Collective holder
exit does not relocate NFT identities or reward ledgers, and permanently blocks
canonical replacement. No operator-controlled custody exit remains. See
[holder return](HOLDER_COLLECTIVE_EXIT.md).

For V12 every predecessor must explicitly repeat `mint_integration_version:3`,
`mint_artwork_profile:3`, `protocol_policy_version:2`, `canonical_schema:12`
and `execution_price_version:1` alongside its own accounting7, custody5, reporting5,
contract pins, assets, deployment, history and retirement transaction. Do not copy
successor role addresses or inject its wallet batching settings. The original
mint chain and Vault determine every token ID, even after replacement. Missing
or mixed epochs cannot support lifetime claims. Check receipt pairs and replay
the financial suffix before relying on [checkpoint3](EARNINGS_CHECKPOINTS.md).

## Operator configuration

Schema 2 accepts an optional `predecessors` array. Omit it for the original
deployment. Configure it for a successor in oldest-to-newest order, ending with
the current deployment's immediate predecessor. The first entry must have no
predecessor on-chain. Configuration is explicit: no unreviewed peer or RPC is
automatically discovered.

Each entry uses the following strict fields; `mint_integration_version` is
optional with their historical defaults noted below:

| Field | Required meaning |
| --- | --- |
| `custody_version` | Required for each predecessor when current custody_version is5. Declare5 with accounting7, or its actual4/5 with historical6; never inherit successor permissions. Historical older accounting keeps its supported version. |
| `accounting_version` | Accounting7 requires7 for every predecessor; historical6/V8 requires6; historical profile5/V5 requires5 and profile4/V5 requires4 and V4 requires3. Other historical configurations retain their supported codec. |
| `mint_integration_version` | Optional per peer: omit or integer1 for historical V9; explicit integer2 only with accounting7 for V10. Boolean/unknown values reject. A V10 peer requires `seadrop_mint` and `seadrop` pins; no automatic relabeling. |
| `execution_price_version` | Optional per peer: omit or integer0 for original LP2; integer1 only with accounting7 and the reviewed execution1/LP3 graph. Boolean, string and unknown values reject. It is never inherited from the successor. |
| `royalty_reporting` | For current exact royalty readers, declare each peer's matching schema5 original-currency profile explicitly; it is not inherited. |
| `deployment_block`, `deployment_block_hash` | Reviewed sealed-deployment anchor, at or before its outgoing retirement; the destination anchor must also precede that handoff |
| `contracts` | Complete fresh7 graph, including `rewards_canonical`, `principal_exit`, matching ProtocolPolicy (V12 uses 2)/Portfolio2/Manager/math/physical executor/core bindings. Historical accounting4 retains its nine base pins; accounting3 retains eight. Use the [API configuration format](FRONTEND_API.md#deployment-configuration). |
| `assets` | Exact historical LP/royalty asset union and descriptors at retirement, using the same API format |
| `history` | Separate complete creation-to-retirement indexer history, using the [history configuration](FRONTEND_HISTORY.md#configuration-and-genuine-coverage) |
| `retirement_transaction_hash` | Successful source-retirement transaction containing the matching successor activation |

The current deployment must also have its own complete `history` configuration.
Predecessors inherit its chain, RPC endpoints, confirmation depth, freshness
policy, fee-intake version and configuration schema. Their accounting version is
explicit; custody_version is also per deployment and never inherited from the
successor. The mint integration flag is also per deployment; omission remains1
rather than adopting a successor's2. Execution-price omission remains0 rather
than adopting the successor's1. They do not inherit the current optional
royalty/earnings reporting configuration. They cannot override inherited fields or contain nested predecessor
lists. Deployment-owned protocol/helper addresses must be distinct across
deployments. Independently pinned `pool_manager`, `state_view`,
`position_manager`, `permit2` and `seadrop` may be shared only under the same role
and exact code hash. A reused collection-specific mint helper, conflicting
shared runtime, cycle or asset/module collision is rejected.

The API supports **up to eight predecessors** and **one million configured maximum
events in total**, including the current history. These are backend request-work
bounds, not protocol migration limits. Allocate each history's `max_events`
within that total. A longer chain or oversized history fails closed and requires
a reviewed backend scaling change; it is never silently truncated.

## How the response is established

1. Verify all pinned predecessor code, bindings and lifecycle at the same
   confirmed hash as current balances. Each source must be retired and retain
   the same original identity as the current NFT. Both directions of every
   source/successor link must match the configured order.
2. Fetch the configured retirement receipts. Require successful execution,
   canonical blocks no later than the current snapshot, exact transaction/log
   identities and bounded ordered logs. The source's `Retired` and destination's
   `Activated` events must commit the same nonzero handoff ID/state root and the
   expected peer controllers. The source's terminal stored commitment must agree.
3. Check controller/coordinator runtime pins at the historical transition too.
   A destination that later retires has a new outgoing root, so its old activation
   is authenticated from the receipt instead of comparing that new root.
4. Replay each predecessor's actual raw ownership/claim logs through its retirement
   block. Its index may stop there permanently. Verify creation anchors, coverage,
   admitted historical assets and the NFT's stable mint ordinal. A later-minted
   NFT has no fabricated pre-mint claims. Import transfers reconstruct ownership;
   they do not create claim revenue or paid marketplace sales.
5. Add current and historical raw LP/royalty amounts per NFT and asset. Retain
   old assets even if the current deployment no longer admits them. Conflicting
   decimal units are rejected; different currencies are never summed into USD.
6. Recheck the historical anchors and then the current snapshot's canonicality,
   confirmation depth and age before returning any success.

The existing `previously_claimed` object returns `available: true`, per-asset
`lp_raw`, `royalties_raw` and `total_raw`, plus provenance for every retirement and
index. `lineage_complete` describes this complete pinned same-chain replay; it
does not prove consensus finality. Current `claimable` amounts are unchanged.

Without configured predecessors, an imported successor still returns explicitly
unavailable lifetime totals. With a configuration that fails verification, the
request fails with the existing sanitized HTTP 503 rather than returning a partial
sum. The protocol status endpoint does not perform this potentially larger replay
and still treats its peer addresses as source commitments.

## Trust and release boundary

Fresh accounting5/6/7 predecessor inventories may reuse only the reviewed external
`pool_manager`, `state_view`, `position_manager` and `permit2` identities in the
same role with the same runtime pin. PoPL modules/helpers must remain distinct;
cross-role collisions and different pins for one shared address are rejected.
Every predecessor still needs its own exact accounting/canonical profile,
retirement/activation proof and complete history. Sharing Uniswap infrastructure
does not establish economic lineage. See the [change audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/today-audit-20261031/REVIEW.md).

RPC observations and operator-maintained complete indexer ingestion remain the
data trust model. Stored SQLite rows and matching event receipts are not a
cryptographic proof of log completeness or L1 finality. Reviewed replacement code
may differ, but it must implement the documented lifecycle/claim ABI and semantics;
hash equality does not replace that review. The service never signs or broadcasts.

The [offline recovery bundle](HISTORY_RECOVERY.md) includes every configured epoch database with per-database snapshots and overlapping-header checks. It preserves all retained raw history and exact checkpoint/review bytes. It is not one atomic graph snapshot or proof of canonical completeness; matching-service/provider admission remains separate.

Actual archive-RPC availability, latency at the configured history bounds,
retention/backups and browser integration need operating qualification under
[hosted services](../TODO.md#task-host-services) and [live history UI](../TODO.md#task-live-history-ui).
There is no integrated bridge or cross-chain ledger-import procedure in this
release. Current governance may end LP and return assets directly to NFT owners;
there is no external custody executor. A later token exchange or deployment is
separate and acquires no same-chain lineage guarantees by copying configuration.
See the [scoped verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/frontend-lineage/VERIFICATION.md).

## Exact-royalty peer declaration

Every accounting7 predecessor, V9 or explicit V10, declares its own
royalty_reporting schema5 and
matching royalty runtime. The lineage builder must forward that declaration;
omitting it or inheriting the current peer's value is rejected. Older declared
schemas remain historical. Preserve exact ticket mapping/cursors and current
owner unpaid rights; imports are not new earnings. Historical6/V8 retains its
explicit declaration too. Fresh7 full raw replay preserves pending whole LP units,
high/low fairness phase and direct credits across verified epochs, without
recrediting import events. Checkpoint1 cannot seed that state. Existing full-lineage work
and qualification limits remain open.

## Execution capability at historical peers

For a compatible V10 handoff from LP2 to an execution1/LP3 successor, set the
predecessor's JSON `execution_price_version` to0 (or omit it), keep its actual
old runtime pins and retain the successor's explicit1. For an execution1
predecessor use1 and its own reviewed capability graph; never select0 simply to
suppress a failed verification. Historical receipt provenance includes1 only
for execution1 peers; absent retains the original0 wire shape. No live price
query is added merely to assemble funded claims/history.

After changing the reviewed reader configuration, preserve raw/index/WAL data,
verify canonical anchors and use a controlled matching-service restart; never
rewrite deployment labels or on-chain state. The lineage fix itself changes no
checkpoint semantic source file; its original checkpoint1/2 lineage exclusion
is historical. Current checkpoint3 supports authenticated accounting7 lineages,
with [separate offline prefix import](EARNINGS_CHECKPOINTS.md#import-a-reviewed-prefix-into-an-extended-graph) for an approved matching shorter graph. Earlier ABI-helper changes retain their
separate explicit rebuild/re-pin requirement; no hash override is introduced.
[Correction and scoped evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/remaining-271-20261111/VERIFICATION.md).
