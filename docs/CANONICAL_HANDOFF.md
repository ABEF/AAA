# Same-chain canonical handoff

The undeployed project uses **fixed-artwork V12**. Match the exact build
on both peers. The published guarded profile is `guarded-fixed-artwork-20261214`.
[Vault RC1](OPERATOR_MANUAL.md#rc1-recovery-checks) uses
`guarded-fixed-artwork-vault-rc1` in a separate offline review. The earlier
`fixed-artwork-20261212` profile and shared `schema17/mint3/V12/execution1/LP3`
labels alone cannot identify either guarded release.
The [source assembler](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
combines the pinned V10 base with the V12 overlay. The top-level Solidity
directory by itself does not represent that build. V10 and compact V11 retain
their own mint2, randomness and record formats. Never mix peers or proofs.
**Production NOT APPROVED.** [Open qualifications](../TODO.md#task-security-chain-recovery).

Verify all 39 bound code hashes for **each** peer against its own addresses.
Read `deploymentCommitment()` on the intended successor coordinator after
it is inert and bound to this source. Record it in the preparation notice.
Changing the Vault runtime changes this commitment even at identical addresses.
The RC1 rehearsal rejected the old destination at `startPreparation`.
After freeze, re-read both handoff IDs, cursors and roots. Compare roots
within the same attempt. An earlier build’s root is never a resume point.
An identity mismatch requires reconciliation before any further calls.
See [replacement and abort](OPERATOR_MANUAL.md#whole-collection-replacement).

## Current exact-LP and exact-royalty compatibility

The royalty header remains five words (currency count, NFT
count, total weight, closed mint end, capacity). Royalty asset rows are 192 bytes
(asset, raw allocation cursor, accounted, liabilities, unallocated, backing).
NFT weight rows are 128 bytes (id, weight, activation ordinal, ticket start).
NFT/currency rows are 96 bytes (id, asset, accrued whole units).

Frozen view export flattens accrued plus all outstanding normalization-book
units. Source books stay intact for abort. The importer starts empty books and
flat accrued units. Import proves unique complete ticket/ordinal coverage,
rarity, cursor/GCD bounds and each currency's summed claims equal liabilities.
The coordinator binds exact source row hashes. Independently review the
economics of any replacement implementation.

### Royalty opening before freeze

1. Read the source royalty ledger's `mintEnd()`, `royaltiesOpenAt()` and
   `royaltiesOpen()`. Wait for the final sale end plus 3,600 seconds, even
   when fewer than 1,000 NFTs sold. Reaching that timestamp alone cannot
   finalize the cohort.
2. Verify the original `RoyaltyOpeningFinalized(cutoff,count,weight)` event and
   the initial allocation of **each** admitted currency. A prior replacement
   restores these flags from authenticated records. Follow its committed
   lineage instead of expecting a second opening event. The internal flags
   are private. If needed, anyone can synchronize the ledger with `syncAll()`
   or `sync(asset)` per currency, with no ETH attached. Use the zero address
   for ETH. Check each receipt, including `InitialRoyaltiesAllocated` for the
   currencies present at opening. Completing ETH alone cannot initialize an
   outstanding ERC20 allocation. A currency admitted later follows its separate
   [unallocated funds policy](ROYALTY_SETTLEMENT.md).
3. Simulate the full freeze against the latest state. An unreadable currency
   can still block capture after opening. Investigate it before proceeding.
   Parking or terminal return cannot make that currency payable. After a
   failed freeze, recheck both controllers, the preparation notice and actual
   parked balances before retrying or cancelling the notice. The failed
   freeze does not undo earlier parking or reopen the sale.

## Supported boundary

The current coordinator binds
`SCHEMA = keccak256("ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12")`.
It uses accounting7, eight-word local Positions and fee intake1. Read the
schema and reviewed deployment commitment on both peers. A sealed V10 source
requires a V10 successor and V10 evidence. Native ETH is asset zero. Each
admitted principal, reserve and reward currency remains explicit. Current
Positions contain no remote location or composition-epoch fields. See
[the position profile](POSITION_V7.md).

The candidate transfers the collection and classified economic state to one
replacement **on the same chain, before collective LP exit starts**. Every
nonempty bucket must be parked at Vault, every physical main/residual closed,
`LiquidityManager.activeSecondaryCount()==0`, and every minted ID must have
its expected fixed traits. The principal records carry classified parked
backing. All physical positions must already be closed. Once
`lpExitStarted` is set, preparation/transition/freeze are permanently blocked,
even after all holder payouts. This importer does not carry terminal principal
liabilities or authorize reopening LP. No external principal/royalty custody
request exists. [Holder exit](HOLDER_COLLECTIVE_EXIT.md) is a separate terminal path.

This release has no integrated bridge, remote ledger or cross-chain canonical
activation, and no operator-custody address can move funds externally. A future-chain
protocol would need separately reviewed transport, verified finality and
replay/ownership boundaries. Post-halt recovery is deferred. There is no
multisig-only or timeout override. Same-chain retirement and activation share
one atomic transaction. A reorganization reverts both. Consumers still wait
for the selected finality policy. Sealed implementations
cannot acquire missing code by changing configuration.

## Fixed modules and authority

[ZZZCanonicalHandoff](../profiles/fixed-artwork/src/ZZZCanonicalHandoff.sol)
coordinates NFT, Vault, membership, LP rewards, royalty rewards and LP-only fee reserves.
The [NFT](../profiles/fixed-artwork/src/ZZZNFTCanonical.sol), [Vault](../profiles/fixed-artwork/src/ZZZVaultCanonical.sol) and
[Fees](https://github.com/ABEF/AAA/blob/7b55c8900f657e29416c887f8223673b128081e9/src/ZZZFeesCanonical.sol) companions are separately deployed, bound once
and checked against their owners at sealing. Rewards creates its immutable
[RewardsCanonical](https://github.com/ABEF/AAA/blob/7b55c8900f657e29416c887f8223673b128081e9/src/ZZZRewardsCanonical.sol)
child in its constructor. Coordinator slot 3 binds that child and verifies
its parent, Access and LP-allocation1. Funds stay in Rewards outside
authenticated funding legs. The companions keep codecs outside the
custody contracts to meet normal EVM code-size limits. They have no configurable
executor, delegatecall, general withdrawal or arbitrary call facility.

The wallet returned by `Access.governance()` directly authorizes preparation,
freeze, commit, abort and reopening after a fully restored abort. There is no
timelock, scheduler or generic controller executor. Anyone can settle the next
captured domain, relay bounded records or advance an exact funding leg.
Relay callers cannot choose owners, balances or recipients.
The guardian pause is separate; unpausing cannot reopen a frozen or retired
canonical deployment. The bootstrap must prepare a destination as an inert
importer before sealing it. Its modules cannot be changed afterward.

The reviewed deployment commitment binds the controller, coordinator, sealed
modules and economic helper code/addresses. A code hash identifies the reviewed
implementation; it does not prove that arbitrary successor code is safe.
The user explicitly accepted this governance trust on 2026-10-17: reviewed
replacement code may differ from the source implementation. There is no on-chain
same-implementation restriction. Governance admission and independent review of
compatible successor economics remain necessary; a malicious approved replacement
could divert LP despite the source's exact-transfer checks. This accepted authority
does not authorize a finality, backing or source-retirement override.

## Sequence and point of no return

For V12 compare `NFT.MINT_ARTWORK_PROFILE() == 3`, `artworkOrderHash()`,
`artworkBaseURI()`, the metadata thresholds, helper `configurationValuesHash()`,
SeaDrop address and code hash against the approved sale on both peers.
Compare the actual [SeaDrop settings](OPENSEA_MINT.md) independently.
The importer rejects a mismatched content root at header import. Check it
**before** freezing. For an unused replacement prepared after the sale,
configure matching historical helper terms before import and leave the
royalty deadline unset. `NFT.setMintEnd` rejects a past end. The royalty header
restores the expired deadline. Do not configure a new future date.

| Step | Source | Replacement |
| --- | --- | --- |
| Prepare destination | Still operates. | Bootstrap binds and configures the unused destination before calling `prepareImport(sourceController)`. Sealing needs separate approval. Importer remains inert. |
| Announce | Governance-approved `startPreparation` names the already sealed importer and exact deployment/review commitments. New work stops. Claims, transfers and permitted drains remain. | Bound to this source only. |
| Drain and freeze | Verify fixed assignments and completed royalty opening. Pause and park every funded LP before governance calls `freeze()`. Require `lpExitStarted() == false`. Global state changes before any balance observations. | Receives the source handoff identity and domain sizes. |
| Settle cutoffs | Phase 8 keeps all rights frozen. Six ordered, permissionless `settle(slot)` calls finalize only the captured amounts; retries cannot repeat a domain. Only completion changes the source to exportable phase 1. | Remains inert; no import or funding can proceed yet. |
| Export/import | `exportRows` commits complete settled domains in batches of at most eight. | `importRows` verifies each exact source record and builds the same rolling roots. Imported ownership and claims remain disabled. |
| Fund | Each one-use leg transfers the exact captured asset into its fixed peer module/companion first. Principal and each reward/reserve class stay separate. | The coordinator verifies the actual receipt, then calls `canonicalAccept` with zero `msg.value`. Companions forward already-funded ETH once; prefunds cannot replace a funding leg. |
| Commit | Governance checks all legs and roots, permanently retires the source. | In the same transaction, validates complete records/backing and activates once. Any failure rolls back both transitions. |

Exports cover every ordered record, including default entries. The coordinator
re-reads each source row when authenticating the import. V12's NFT header
carries minted count, artwork order hash and content root. Each 128-byte row
carries the ID, current owner, original mint recipient and sale stage. The
destination reconstructs fixed traits from the one-based ordinal and restores
the original recipient's phase and lifetime books independently of transfers.
Verify shares, activation, exact LP pending/phase/direct books, whole-unit
royalty entitlements, reserves, admitted assets and protected unallocated balances.
Both commit and funded abort preserve the expired sale. The next unused
ordinal stays unused. No V12 randomness or reveal step exists.
[Review approvals and escrow records on both peers](OPERATOR_MANUAL.md#check-approvals-before-commit-or-abort-completion)
before committing or completing an abort. A destination can already have
its own operator grants. On abort, ordinary transfers can resume while
the restored source is still paused. Confirm canonical state even if the
cancelled importer still returns a matching owner.

Operator approvals are deliberately not imported. Existing minted IDs retain
the original collection/Vault identity; current custody routing is remapped to
the replacement. Ordinary holder redemption remains unavailable;
a later collective LP shutdown requires its separate governance action.

### Isolated V12 verification

Run the [fixture preparer](../rehearsal/fixed-artwork-v12/prepare.py) from
the repository root with installed dependencies. Use a fresh directory
for every new source revision. It reserves a new verified capsule and adds
only the handoff test and its test dependencies. Do not use the test tree
for deployment preparation.

```sh
python rehearsal/fixed-artwork-v12/prepare.py --output cache/NEW-v12
cd cache/NEW-v12
forge test --offline --use /path/to/verified-solc-0.8.26 --match-contract '^FixedArtworkHandoffTest$' -vv
```

The [three-NFT fixture](../rehearsal/fixed-artwork-v12/FixedArtworkHandoff.t.sol)
uses synthetic Access live-state flags, correlated prices, a mock token and
one simulated LP leg. It runs the actual SeaDrop V1 runtime, all six account
domains and both V12 coordinators locally. The [scoped results](../rehearsal/fixed-artwork-v12/RESULT.json)
show that commit and fully funded abort both passed with current-owner
claims, parked principal and separate reserves. Freeze failed one second
before opening, at opening before synchronization and after syncing only
ETH. It succeeded after the remaining initial allocation. The fixture
invokes no seal and submits no public transactions.

Independent release review, maximum workloads,
physical LP custody, escrows, provider fees and marketplace adoption remain
separate gates.

## Workflow size and relay budget

Small batches bound one call, not the complete handoff. Count the actual minted
NFTs `N`, permanently registered buckets `B` (including reservations), lifetime
pool aliases `L`, admitted LP currencies `A` and royalty currencies `R` at freeze.
Four bucket slots do not cap `L`; same-pair moves can add aliases over time.

| Ordered domain | Fixed-artwork V12 rows | Compact V11 rows |
| --- | --- | --- |
| NFT | `1 + N` | `33 + N` including 32 artwork pages |
| Vault | `1 + B + L + N + A` | Same |
| Membership | `1 + N` | Same |
| LP rewards | `1 + A + N + K`, with `K=2023` if `N>0`, otherwise `0` | Same formula with `K=253` if `N>0` |
| Royalties | `1 + R + N * (1 + R)` | Same |
| Fees | `1 + A + B * A` | Same |

Read coordinator `recordCount(slot)` and each bound module's `canonicalCount()`
once captured and reconcile them to this
schema. V12 totals `6 + 5N + NR + 3A + AB + B + R + L + K` rows.
Compact V11 uses 38 instead of 6 and its own LP page count. With separate direct calls and
maximum eight rows per export/import, those two phases need at least
`2 * sum(ceil(domainRows / 8))` calls, plus `3A+R` funding legs, freeze,
six settlements, completeImport and commit. Zero-value legs still need their
authenticated acknowledgment. Preparation, parking, deployment, confirmation
waits, receipts and retries are additional work.

The following V12 planning examples assume one bucket and one alias, ETH
and ZZZ in LP accounting, and ETH included in the royalty count. A fully
funded abort replaces commit with abort, one return per funded leg and
`finishAbort()`. These are arithmetic lower bounds. They assume eight rows
per batch whenever possible within each domain. They do not measure gas,
transaction fees or completion time.

| Minted NFTs | Royalty currencies | Total rows | Export batches | Import batches | Calls through commit | Calls through fully funded abort |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 2 | 2,062 | 260 | 260 | 537 | 546 |
| 1,000 | 1 | 8,040 | 1,009 | 1,009 | 2,034 | 2,042 |
| 1,000 | 17 | 24,056 | 3,011 | 3,011 | 6,054 | 6,078 |
| 1,000 | 65 | 72,104 | 9,017 | 9,017 | 18,114 | 18,186 |

### Plan direct V12 calls and interruptions

The [offline planner](../rehearsal/v12-replacement/plan.py) checks the pinned
V12 compiler input and ABI. It estimates no fees and makes no RPC calls.
Provide all five counts as unsigned decimal integers. This release requires
two LP currencies, native ETH and fixed ZZZ.

| Input | Read from the same confirmed state |
| --- | --- |
| `--minted` | `NFT.mintedCount()`, also equal to `Vault.sequence()`. Include dormant NFTs. |
| `--buckets` | `Vault.bucketCount()`, including empty reservations. The main and its secondary share a logical bucket. |
| `--aliases` | Count distinct lifetime pool IDs in the complete reservation history, including any inherited aliases on a successor. Cross-check ordered `VaultCanonical.aliases(i)` and `aliasBucket(pool)` against the authenticated inventory. A failed RPC does not prove the end of the list. |
| `--royalty-currencies` | `RoyaltyRewards.assetCount()` including ETH, all admitted tokens and zero balances. Unused capacity adds no rows. Separately verify `Rewards.assetCount()==2` and both LP identities. |
| `--base-bytes` | Exact payload byte length of `NFT.artworkBaseURI()` in UTF-8 before ABI padding. Keep the trailing slash. |

The guarded account trie gives this planning example. Neither parking nor a
freeze was performed to obtain these counts.

~~~sh
python3 -I -B rehearsal/v12-replacement/plan.py --minted 1000 --buckets 1 --aliases 1 --royalty-currencies 65 --base-bytes 40
~~~

There are 66,066 royalty rows out of 72,104 and 71 separate funding legs.
Even empty records and zero-value legs require their own acknowledgments.
At the same dimensions, increasing density changes storage writes and the
number of nonzero calldata bytes. V12 keeps the same uncompressed record
lengths. No LP node bitmap from compact V11 applies.

| Export / import page sizes | Direct commit calls | Commit calldata bytes | Fully funded abort calls | Abort calldata bytes |
| --- | ---: | ---: | ---: | ---: |
| 8 / 8 in each domain | 18,114 | 15,100,680 | 18,186 | 15,105,512 |
| 8 / smaller LP and royalty imports | 29,019 | 16,191,180 | 29,091 | 16,196,012 |
| 1 / 1 in each domain | 144,288 | 25,699,296 | 144,360 | 25,704,128 |

Use `--import-page 8,8,8,1,4,8` for the middle row. Both this and
`--export-page` accept six independent limits in NFT, Vault, membership,
LP rewards, royalties and fee-reserve order. Count the tail in each domain
separately. A page of eight 992-byte LP nodes carries 8,548 calldata bytes.
If even a single row exceeds a real limit, or freeze, a settlement slot,
funding, return or final validation fails, shrinking pages cannot repair that
operation. Prove the full path and recovery **before freeze**, including
every asset's ability to transfer in both directions. Reserve time and
funds for the entire abort. Do not select a capacity from direct-call counts.

When resuming, verify the peer identities, phase, handoff ID, roots, all six
`recordCount` and `assetCount` values and each cursor at one canonical block.
Use the planner's counts only for a matching snapshot. A source may be in
phase 1 before all rows have been exported. The importer must have completed
and be in phase 2 before funding. Use exact identities, never a count as a
list of instructions.

* After complete import and before abort, add `--after-import-funded 10`
  only if ten distinct legs have matched `funded` and `incomingFunded`
  flags, backing and receipts. This example leaves 62 calls to commit or
  12 calls to abort with those ten returns.
* After a confirmed abort, also use `--abort-returned 4` if four of those
  legs have confirmed `returned` and restored balances. The example then
  needs six returns and `finishAbort()`. Use zero if none have returned.
  Never count a leg twice or expect the original incoming flag to remain
  set on a returned leg. Commit is no longer available.
* A pre-funding abort in source phase 8 or 1 needs `abort()` and
  `finishAbort()`, subject to destination cancellation and backing checks.
  Do not assume the remaining export or import work must complete first.

For interruptions before, during or after row relay, use the [remaining
work procedure](OPERATOR_MANUAL.md#size-a-paused-v12-replacement).
It checks the two coordinator phases independently and counts the tail
of each domain from its actual cursor. Full import cursors alone leave
one more call before funding. At 36 of 71 funded legs with no returns,
36 calls lead to commit, 38 to immediate abort and 108 through the rest
of funding and full return. Once abort starts and 36 of 71 legs have
returned, 36 calls remain including `finishAbort()`. These are mutually
exclusive paths. Check [the offline scenarios](../TODO.md#offline-replacement-and-accounting-checks)
before budgeting. Independent backing and live fee review remain required.

The [arithmetic checks](../evidence/v12-replacement-20261213/INDEX.json)
cover 2,700 progress combinations for 71 legs, 64 uniform page-size pairs,
15 invalid inputs, several alias counts, partial sales and independently
encoded ABI samples. Reproduce with the [verifier](../rehearsal/v12-replacement/verify.py)
using the private pinned `--accounts` populated account projection,
`--context` Q03 address directory JSON, reviewed `--cast` binary for local ABI
encoding and a new `--output` file. No signing or transactions are involved.
The historical 2,801,123 internal gas peak covers selected steps on three
NFTs. Do not multiply it by these counts. Measure the exact cold envelopes,
wallet overhead, compressed posting fees, retries and finality separately.

### Guarded V12 replacement rehearsal

The [maximum-count replay](../evidence/v12-replacement-20261214/INDEX.json)
started at the [reopened day-ten checkpoint](../evidence/v12-cohorts-20261214/INDEX.json).
It used one pool, one alias, two owners, 1,000 activated NFTs and 65 royalty
currencies. The receiver is a synthetic projection of the 39-role empty
graph with an inert importer binding and an unset royalty deadline. These
are fixture inputs. Bootstrap, preparation of the importer, sealing, escrow
release and live constructor history still require independent checks.

The source synchronized every currency, announced preparation, paused and
parked positions 8 and 9 before freezing. Both coordinators processed all
72,104 rows and compared the six domain roots. Each of the 71 funding legs
had a positive balance. One fully funded snapshot was used twice.

| Branch | Checked outcome |
| --- | --- |
| Commit | Source retired, successor operating, expired sale deadline preserved. |
| Abort before commit | Import cancelled, each transfer reversed with exact deltas, original system operating but paused, principal parked. |

The rights digest matched before and after each branch. It includes the
artwork order, owner and original recipient, mint stage, activation order
and weight, parked principal, contribution and shares, individual and
collective LP amounts in ETH and ZZZ, royalty liabilities, cursors and
all 65,000 NFT–currency amounts. Each branch exercised one holder's LP
ETH, LP ZZZ, royalty ETH and one ERC-20 royalty claim and rejected claims
on the inactive side. The two branches are mutually exclusive. Aborting
after a successful commit is impossible.

#### Experimental grouping only

The [test harness](../rehearsal/v12-replacement/Maximum.t.sol) groups
only relay work. It pins the handoff and initial cursor, reads the frozen
source bytes again for import and checks the final cursor. Each coordinator
call still handles at most eight rows. It never groups governance or funding.

| Work | Direct coordinator calls | Simulated outer groups |
| --- | ---: | ---: |
| Export | 9,017 | 1,130 |
| Import | 9,017 | 1,320 |
| Freeze through commit, including controls and funding | 18,114 | 2,530 |
| Freeze through fully funded abort | 18,186 | 2,602 |

The final harness used up to eight pages per export group. Import groups
used two pages for LP rewards, eight for royalties and four elsewhere.
The [focused control](../rehearsal/v12-replacement/Probe.t.sol) refused
a stale cursor. Grouping eight LP reward pages at cursor 0 failed within
the 19M test call allowance, leaving the cursor and rolling root unchanged.
The failure returned no reason bytes. Four groups of two pages each
advanced to cursor 64, consuming 33,254,767 simulated gas units in total.
This supports smaller groups in high-write domains. It does not establish
a production gas limit, transaction cost or available relay.

Keep the direct plan for operations. Validate actual per-call estimates,
wallet overhead, retry costs, posting fees and finality. Fewer submissions
can still cost more gas. The runner also charges all three rights scans,
test scaffolding and both branches to one counter. Never use that number
as a transaction limit or fee quote.

#### Owner layouts and interruptions

The [additional paired runs](../evidence/popl-next-20261230/HOLDERS.json)
transferred all 1,000 active NFTs before freeze. One case used 1,000 owners.
The other used 100 owners with five NFTs each and 500 with one each. Both
branches checked every owner, balance and rights digest, all 71 funded legs
and four sample payouts on the operating peer. The frozen transfer failed.

At royalty cursor 32,064 the rehearsal delayed export and import for 420
seconds each. The job wrapper rejected replay of the old cursor. The roots
and confirmed cursors stayed unchanged. After the 36th funding and return
legs, the contracts refused duplicate transfers after 900 seconds. These
are simulated gaps. Rebuild the job from confirmed state on actual restart.
A process crash, real escrow compatibility and chain finality remain untested.

The measured grouped work and selected terminal calls consumed about 13.26
to 13.28 billion gas across each branch. Applying the historical 20,000,000
wei/gas rate gives roughly 0.265 ETH for those measurements alone. Warm state
and test overhead affect this calculation. Budget the direct calls separately,
including preparation, freeze, settlement, import finalization, wallet and
calldata costs, posting, retries and finality. No grouped relay is approved.

For a changed scenario use `rehearsal/popl-next/owners.py` with the same six
runner arguments below and `--layout distinct` or `--layout mixed`. Give each
run a fresh directory. With both generated directories in the same private
parent, run `python -I -B rehearsal/popl-next/costs.py PARENT DISTINCT_DIR MIXED_DIR NEW_JSON`
using directory names relative to that parent. Keep private state and logs
out of the project record.

#### Bounded V12 relay candidate

The [optional helper](../rehearsal/v12-replacement/V12Relay.sol) gives
one reviewed coordinator pair a shorter submission path. Both V12 peers
and all six accounting formats stay unchanged. No new role, asset holder,
generic executor, replacement release or journal is required. Review this
helper separately from the 39-contract build. It remains unapproved.

* One `pages` call handles consecutive records in a single domain. It binds
  chain, coordinator runtimes, controller links, attempt, phases, slot,
  start cursor and running root. It checks the final cursor. Each inner
  coordinator call still processes at most eight rows.
* Export groups contain up to 64 rows. Imports begin only after the full
  source snapshot. Import in slot order with caps 32, 32, 32, 16, 64, 32.
  Earlier imported slots must match the source roots. The helper fetches
  each record from the frozen source, and the importer reads it independently.
  The original export logs remain necessary for independent reconciliation.
* One `backing` call selects up to eight strictly increasing indices in
  a single slot. Check the common snapshot root, both phase values, and
  source funded/returned and destination incoming flags. The coordinator
  still handles each asset individually, including zero-value legs. A
  stale entry or failed inner call reverts the entire group. Direct calls
  and earlier confirmed groups keep their effects.
* The helper cannot freeze, settle, finalize import, commit, begin abort
  or finish it. Anyone may still relay the original permissionless work.
  After any competing advance, rebuild from the two confirmed peers.

The [operator comparison](OPERATOR_MANUAL.md#review-grouped-v12-calls)
uses the same 1,000-NFT, one-bucket, one-alias, 40-byte URI assumptions
as the direct plan. Count ETH in the royalty currency total. The first
four rows start before freeze, the last starts after full funding.

| Scenario | Direct submissions | Grouped submissions | Direct calldata bytes | Grouped calldata bytes |
| --- | ---: | ---: | ---: | ---: |
| 17 currencies, commit | 6,054 | 963 | 6,396,120 | 187,948 |
| 17 currencies, fully fund then abort | 6,078 | 970 | 6,397,688 | 189,864 |
| 65 currencies, commit | 18,114 | 2,471 | 15,100,680 | 485,052 |
| 65 currencies, fully fund then abort | 18,186 | 2,484 | 15,105,512 | 489,680 |
| 65 currencies, abort from fully funded | 73 | 14 | 4,836 | 4,632 |

Maximum grouping keeps 1,130 export and 1,320 import groups. Funding
and returns each need 12 groups at 65 currencies. Each page group has
196 input bytes. A backing group adds 32 bytes per index to that base.
The figures exclude transaction envelopes, deployment, wallet wrapping,
log data, retry, posting and finality. Fewer confirmations and fewer
input bytes do not guarantee lower gas, lower fees or faster finality.
Preserve the alternative direct budget, including full abort recovery.

Use [the mixed-owner replay](../rehearsal/v12-replacement/replay_relay.py)
with the same six private runner inputs described below and a fresh output
path. It constructs the helper inside the offline test VM. It compares
the allocation, roots, rights, backing and next payouts against the
[prior mixed-owner result](../evidence/popl-next-20261230/HOLDERS.json).
Correlate the [new evidence](../evidence/popl-integrity-20261230/RELAY.json)
with the exact helper source. The separate [fault controls](../rehearsal/v12-replacement/RelayControls.t.sol)
use synthetic peers for deliberate interruptions. They do not measure V12 gas.
Use a fresh offline Forge test directory containing only those controls and
the helper together, Solidity 0.8.26, Cancun, via IR, optimizer 200 runs
and `--isolate --match-contract '^RelayControlsTest$'`.

#### Review size and restart evidence

Use the [budget procedure](OPERATOR_MANUAL.md#size-the-next-relay-group)
for a direct helper call. The original maximum group is only a starting
point. An independently verified successful estimate above the gas cap
can justify halving a prefix. A failed simulation, missing estimate,
expired review, changed anchor or uncertain receipt cannot. The helper
does not split calls itself. Never queue dependent calls against the
old cursor. Obtain new evidence after every confirmed step, including
the first half of a split group.

For a missing or competing transaction use the [receipt procedure](OPERATOR_MANUAL.md#recover-one-interrupted-relay-submission).
The checker reconstructs exact calldata and the expected state change
from one saved review. It checks ordered coordinator events, recomputes
rolling page roots from frozen bytes and checks the final export commitment
when applicable. For funding and return, compare actual parent balances
and all three flags on both peers. Other transactions or independent
donations in the same interval can require manual reconciliation. Never
infer a successful submission from the end cursor, the absence of an error
or a matching total balance. Keep the original artifacts and a separate
decision record. These tools parse supplied evidence offline. Verify RPC
authenticity, finality, chain ancestry and current approved runtimes separately.

New isolated runners use the same private inputs as the maximum harness
below, each with a fresh output directory. [Cold groups](../rehearsal/v12-replacement/cold_relay.py)
measure actual relay calls after checking storage warming across isolated
calls. [Contract wallets and royalty receipts](../rehearsal/v12-replacement/replay_receipts.py)
use altered ownership and new payments. Compare the second runner's
frozen digest with its own terminal rights after removing only the known
late-payment increments from the comparison. Never substitute one
scenario's root for the other. See [the evidence and limits](../TODO.md#replacement-safety-and-recovery).

The cold-access control measured 2,107 gas on a first storage read,
117 on the repeated read and 2,107 again in the next isolated call.
Across 1,000 NFTs and 65 currencies the observed maxima were 5,765,242
gas for export, 15,731,706 for import, 2,083,150 for funding and
1,771,590 for return. These are VM call deltas, including measurement
overhead. They cannot establish an inclusive provider estimate, wallet
cost, posting fee or available block capacity.

| Reduced-allowance probe | Original group | Test gas allowance | Smaller calls | Largest smaller call |
| --- | ---: | ---: | --- | ---: |
| LP slot 3 export, cursor 1,024 | 64 rows | 4,269,571 | 32 + 32 | 2,924,572 |
| LP slot 3 import, cursor 1,024 | 16 rows | 4,421,672 | 8 + 8 | 3,067,717 |
| Royalty slot 4 funding, indices 8–15 | 8 legs | 1,562,292 | 4 + 4 | 1,101,588 |
| Royalty slot 4 return, indices 8–15 | 8 legs | 1,328,624 | 4 + 4 | 944,826 |

Each probe replayed the same predecessor. The smaller calls matched
the original whole-group progress, roots or backing. Four such splits
add four successful submissions across the full abort path, plus any
failed attempts. The refusal data was empty. Empty data alone cannot
diagnose an out-of-gas failure on a live chain.

The separate contract-holder run measured a larger import peak of
15,771,495 gas. It verified all 71 funding legs, one pre-freeze royalty
round and 30,000 additional raw units per tested currency on both branches.
With 1,500 weighted tickets that gives exactly 20 units per weight for
each of ETH and one token. Source receipts above the cutoff and destination
prefunds remained separate. Recovery before backing restoration, while
paused, by an unauthorized caller or with a zero review hash was refused.
After authorized recovery a repeated call credited zero. An additional
single-unit token receipt raised the sum of claims by exactly one.
See the [holder controls](HOLDER_PREFLIGHT.md#interpreting-the-isolated-holder-checks)
before applying this evidence to a real custody setup.

#### Recheck this result offline

From the repository root, verify the recorded logs and counts without
a node or access to the private account files.

```bash
python3 -I -B rehearsal/v12-replacement/review_maximum.py \
  evidence/v12-replacement-20261214/MAXIMUM.txt \
  evidence/v12-replacement-20261214/PROBE.txt
```

For a changed scenario, the [runner](../rehearsal/v12-replacement/maximum.py)
requires the matching private Q03 root (`--cache`), original guarded
population directory (`--population`), day-ten `private-reopened.json`
(`--checkpoint`), pinned `--solc` and `--forge` executables and a fresh
private `--output` directory. The [boundary probe](../rehearsal/v12-replacement/probe.py)
uses `--replay` pointing to the exact successful private output, the same
two tools and a separate empty output path that does not yet exist.
The Solidity files are templates for these runners. Never import either
synthetic allocation into a service or use it for an approval decision.

### Historical mint2 budgets

For `N=1000, B=1, L=1, A=2, R=1`, V11 has 6,302 rows. Using up to eight rows
per call gives 1,582 export/import calls, seven funding legs and nine control
calls, for 1,598 direct calls before preparation, parking and retries. Gas may
require a smaller page, particularly during dense imports. The V10 comparison
is 9,040 rows and 2,284 direct calls under those same dimensions and page limits.
Rehearse the actual dimensions and abort budget
before freezing. Preserve cursors, roots and backing; do not omit history or
increase batch limits just to reduce the estimate. No silent lifetime-alias cap
or emergency import override exists.

### Compact V11 record order

The NFT domain retains its header and full minted records. It groups the 1,000
draw slots into consecutive 32-entry pages of big-endian `uint16` values. The last
page has eight entries. Index ranges 0–599, 600–899 and 900–999 correspond to the
three rarities. Zero is an identity mapping entry and remains zero on the inert
importer. Other values restore the exact draw overrides.

The LP child retains its eight-word header, ten-word asset records and eight-word
NFT seeds. It covers all 2,023 logical nodes in 253 ordered pages of up to eight
indices. Each page begins with a bitmap byte, low bit first. For every set bit,
the next payload is the original 31-word ABI node, ordered by index. Any node
with nonzero pending funds or either nonzero carry limb is included. An empty page
is one zero byte. The tail has seven indices. All weights and direct credits
are seeded before the first LP page, including when that page is empty.

Zero artwork slots and empty LP nodes stay pristine under the sealed importer
lifecycle and its ordered one-use writers. The source supplies and authenticates
the complete packed values and presence bits. Individual and collective trees,
full-width carry, per-currency liabilities, outstanding and direct totals,
prefunds and classified backing still reconcile separately. [Exact layout](POSITION_V7.md).

The 1,000-NFT V11 fixtures each carried 7,303 rows. The sparse run used up to
eight wire rows per relay call. The dense run used two LP rows per call. Both
measured a 4,411,307 gas peak inside their EVM call frames. Budget live work
from fresh direct estimates and complete fees. [V11 measurements](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#e18-compact-v11-handoff).

The historical V10 three-NFT rehearsal measured 385 export and 385 import calls
through included receipts. Peak padded gas was 993,032 for export and 3,868,910
for import. Measure the largest call and the complete sequence for the exact
selected population, currency set, aliases and provider before freezing. [V10 evidence](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#e18-same-chain-cutover-and-funded-abort).

## Backing, cutoffs and late receipts

Freeze captures every admitted ledger and classified fee-reserve balance before
settling any domain. Settlement is split into bounded domain calls, while the original cutoffs
remain immutable across blocks and operator outages. Only the captured pending
amount is allocated under the frozen membership.
Subsequent plain transfers cannot change the export root or substitute for a
captured obligation. Native Vault principal/quarantine, native Fees reserves, native
individual/collective whole-unit books and converted credits, and native royalties are
separate custody/accounting domains. Native currency remains a single admitted asset per applicable ledger. LP pending/phase/direct books and royalty whole-unit liabilities are carried exactly; converted ETH is not earned twice. The governed maintenance budget (default 3%, maximum 10%) does not haircut
claims or reserves. This direct handoff uses exact token units without conversion.

Unassigned source-companion donations are not exported or stored as new per-asset
freeze baselines. On abort, the fixed coordinator verifies an exact incoming balance
increase before the companion restores only that amount, preserving unrelated
prefunds. Importer acceptance separately retains its own pre-funding baseline.
This avoids allowing dust donations to add source freeze storage work.

Destination royalty donations remain unallocated at activation. These receipts
cannot become retroactive rewards. The retired royalty ledger can still receive
marketplace payments. Its permissionless [`forwardLate(asset)`](https://github.com/ABEF/AAA/blob/7b55c8900f657e29416c887f8223673b128081e9/src/ZZZRoyaltyRewards.sol)
sends the actual balance of that currency to the fixed immediate successor.
It can forward even an unadmitted ERC20 if its balance and transfer behave
correctly. Repeat one hop at a time for retired intermediaries. Forwarding
does not grant admission or allocate the receipt. At the active destination
check admission, synchronization and any explicit unallocated-funds review.
For timing, original-currency checks and allocation calls use the
[royalty reconciliation procedure](OPERATOR_MANUAL.md#reconcile-royalty-payments-during-replacement).
Inventory cached receivers,
currencies and pending orders before cutover. Creator inboxes and remote fee
intake do not exist in the current candidate. Unknown unsolicited tokens do not
expand its bounded handoff inventory.

Before either final decision, [review both collections' permissions](HOLDER_PREFLIGHT.md#review-transfer-permissions-on-both-collections).
Use the destination NFT import cursor, since its declared count includes
IDs it has yet to import. Repeat after any intervening approval. During
abort, only the dedicated approval scan accepts the cancelled target.

## Cancellation and recovery

Before freeze, the existing exact-notice cancellation restores ordinary operation.
After freeze, including partial settlement/funding, `abort` permanently cancels
the importer. Every leg that actually left must return in exact units; retries
cannot return it twice. Native return funding first reaches the source companion,
then `canonicalRestore` receives a zero-value acknowledgment and forwards that
already transferred amount. It must not demand another copy of ETH as `msg.value`.
Unfunded legs are not fabricated, and source/destination prefunds remain separate.
`finishAbort` checks all returned legs and module backing before reopening source
rights. Successfully settled cutoff accounting remains settled. The original
pause and parked LP require separate operator review before maintenance resumes.
No timeout, administrator balance edit or emergency principal withdrawal bypass exists.

After source retirement, abort and source reopening are impossible. The active
replacement can later prepare another reviewed same-chain replacement; old
deployments remain retired. Losing an asset dependency during a partially funded
handoff can keep rights frozen until exact restoration is possible. No universal
recovery promise is made for a broken or malicious token.

### Recover receipts sent to a cancelled importer

An aborted destination stays permanently cancelled; it cannot reopen or pay its
inert imported NFT accounting. After `finishAbort()` has restored every funded
leg, its coordinator can return remaining royalty receipts to the authenticated
current canonical royalty receiver. This is a separate reviewed **current-weight**
allocation, not an override of the aborted import or a reconstruction of past
receipt-time entitlements. It never sends principal or funds to a chosen wallet.

1. Read `cancelledRoyaltyReturnController()` on the **cancelled** coordinator. It
   initially resolves to its original source. That source must be operating or
   retired, proving abort restoration completed. While it remains frozen/aborting,
   no recovery is permitted.
2. If the resolved controller has since retired, call
   `advanceCancelledRoyaltyReturn()` once per completed successor hop. Anyone may
   submit this bounded metadata-only call; there is no target argument. A hop
   compares its immutable original import chains with the retired source's frozen
   export chains through the existing fixed Vault companion's read-only check. A successor currently frozen/importing must first finish or
   abort its later handoff. Later changes to its current snapshot do not erase its
   original import proof. Repeat until the resolved controller is operating.
3. The current target must be sealed, unpaused, outside preparation, with an open
   royalty window and a positive active cohort. Admit the exact currency there
   first if necessary. Review the cancelled receiver's actual balance, target,
   receiver and current active weights; record a nonzero `bytes32 reviewHash`.
   This hash records the review; it does not prove token safety or bind a live
   snapshot by itself.
4. From the **target's current governance wallet**, call the cancelled
   coordinator's `recoverCancelledRoyalties(asset, reviewHash)`. Use the zero
   address for native ETH, otherwise the exact ERC20 address. Send no ETH value.
   The function syncs the target, transfers all remaining physical units of that
   currency from the cancelled royalty receiver, and syncs again. Those units
   accrue to the captured current active weights; preexisting target unallocated
   balances remain separate. Holders then use normal original-currency claims.
5. Re-read balances and receipts. A later receipt at the cancelled address needs
   another reviewed recovery. Authority, lifecycle, target or membership changes
   during callbacks revert the entire operation. Taxed, rebasing, blocked or
   otherwise incompatible tokens may still fail; there is no universal sweep.

`CancelledRoyaltyReturnAdvanced` and `CancelledRoyaltiesRecovered` record routing
and movement. Count the target's actual credited receipt once, never movement as
additional income. These functions do not revive the cancelled NFT collection,
change old earned liabilities, bypass abort backing, swap assets or reopen LP.
Target-chain gas, provider and operating qualification remain separate release work.

## Integration and qualification

V12 requires matching mint3, ProtocolPolicy2, accounting7, custody5, portfolio2,
maintenance3, confirmation3, Budget4, execution1, LP routing3 and fee intake1.
Qualify API, indexer and keeper consumers with exact schema, version and runtime
checks before adoption. Legacy WETH profiles and
predecessor epochs retain their own currency/version interpretation; saved nonce,
receipt and pending journals cannot be reset or reinterpreted as a native upgrade.
Historical native2/accounting3/accounting4 artifacts cannot serve accounting7 merely
by relabeling a manifest. Accounting7 website/service acceptance remains open; public
DEPLOYMENT is null, signing stays Anvil-only and existing fixtures are unchanged.

Keeper reads `canonicalState()` strictly and stops all new transaction submissions
while frozen, importing, retired or cancelled; it continues recovery of already
submitted receipts. The old isolated staging service has not been upgraded.

API/indexer/frontend integration must expose lifecycle and successor identity,
stop presenting a retired source as active, follow complete deployment lineage
for lifetime claimed totals, and distinguish imported `Transfer` events from new
mint sales. Marketplace collection recognition and source retirement notices
also need rehearsal. Export relaying, gas at the complete admitted asset
domain, target-chain operation, qualified successor templates and independent
audit remain release work. A local handoff test is not cross-chain qualification.

Import preserves a contract owner's address without calling ERC721 receiver
callbacks. An escrow hardcoded to the old collection may be unable to release
the replacement NFT even on the same chain. Contract-owner compatibility and
marketplace escrow cutover therefore require review before approving a handoff;
preserving an address alone does not prove recoverable ownership. Use the implemented
[confirmed holder inventory](HOLDER_PREFLIGHT.md), resolve flagged contracts before
freeze, and rescan frozen ownership before final review. It reports gaps and never
automatically approves release compatibility.

## Operator policy for pending reveals

This section applies only to the historical mint2 profiles. V12 uses the
[fixed order at mint](OPERATOR_MANUAL.md#fixed-artwork-at-mint) instead.

The selected policy is qualified/funded provider operations plus stopping new
minting and finalizing every existing draw before freeze. Use [the operator
manual](OPERATOR_MANUAL.md#whole-collection-replacement) and the read-only
`/v1/mint-readiness` observation. No pending-request carry/reroll path is selected.
An unanswered original request still blocks this replacement; postpone/cancel
preparation and resolve it with the original provider. Ordinary LP pool migration
has no reveal-completion requirement. Collective holder return also does not
require completed reveals, and permanently disables this canonical path. Escrow compatibility requires separate
rehearsal before freeze; no owner rewrite is authorized.
