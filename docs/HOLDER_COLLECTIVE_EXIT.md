# Collective LP exit to NFT holders

The fixed-artwork V12 candidate uses accounting 7 and custody 5.
Keep the mint2 V10 and earlier V9 peer identities separate. Production is
**NOT APPROVED**. Existing deployments and evidence keep their original scope.

For Robinhood, verify the [rollup inventory reader](OPERATOR_MANUAL.md#verify-the-robinhood-principal-reader)
before using the optional batched read. For direct accounts, check the
[final envelope](OPERATOR_MANUAL.md#check-the-final-direct-wallet-simulation).
For Safe governance, also [verify the inner settlement](OPERATOR_MANUAL.md#reconcile-a-safe-principal-payment)
from consecutive inventories and independent block events. These reviews
preserve the current owner's recovery option for every unpaid pair.

Use the [unified Safe review](OPERATOR_MANUAL.md#verify-a-safe-payout-with-unified-rc1)
or the [standalone pair tool](OPERATOR_MANUAL.md#capture-the-two-payout-blocks)
with its original package. Capture both inventories as soon as the Safe receipt reaches the reviewed depth. Two successive blocks
can share a timestamp. Check the transaction slot and parent hash, both ZZZ
identities, all ordinals and independent ownership events. If either snapshot
expires, preserve the debt and obtain verified historical records.

## Check gas before distribution

For the [RC1 distinct-owner scenario](OPERATOR_MANUAL.md#rc1-recovery-checks),
the first 32-ID simulation returned success at 94,303 gas with zero
payments. With the reviewed 24M call allowance the same batch paid
all 32 and used 3,609,219 trace gas. The loop can stop before emitting
an event. Reconcile every ID against the confirmed ledger, including
transfers, retries and owner claims. Keep the configured budget and
review actual fees separately. Neither figure is a live fee quote.

For [contract holders](OPERATOR_MANUAL.md#resolve-a-deferred-contract-payment),
separate a batch that stopped early from a payment that reverted inside the
per-recipient allowance. The RC1 mixed contract batch paid two and deferred
30 with a 24M outer allowance. Reducing the retry to one ID still deferred
a costly wallet. Check outstanding pairs, then simulate the exact receiver.
Any policy change requires a separate governance review. The owner's
fallback remains available in Ready without waiting for a failed batch.

### Check the wallet's final gas limit

The [cold RC1 comparison](ROBINHOOD_GAS.md#cold-rc1-entry-and-payout-checks)
tested the same 32 IDs before and after transfer. At 94,318 padded gas
neither group attempted a payment. At the reviewed 24M limit one paid
all 32 and the other paid two. If a wallet changes the gas, nonce, fee
terms or call, stop and [compare the exact draft](OPERATOR_MANUAL.md#compare-the-final-payout-draft).
An incomplete simulation needs a smaller reviewed group or receiver
diagnosis. A successful receipt still requires per-ID reconciliation.

## Settle a mixed receiver batch

In Ready, compare each allocated pair and paid flag with the claimable
amounts for that ID. Sum unpaid ETH and ZZZ separately in raw units.
The sums must equal `Migration.remainingETH()` and `Migration.remainingZZZ()`
at the same confirmed block. A paid ID keeps its historical allocation and
has zero principal claimable. Check holder rewards separately. Resolve a
mismatch before issuing another payment.

The [isolated RC1 continuation](../evidence/popl-offline-20261231/VAULT_RC_REPRODUCTION.json)
recreated the four settled IDs from the original 32 at the unchanged
180,000 gas allowance. All 28 retries deferred again. Owners transferred
14 NFTs to a compatible wallet in the simulation. Governance then paid
that wallet for each ID. The other 14 owners used their own fallback.
Governance paid the remaining 968 IDs in 31 batches. Including the first
four payments, 985 were distributions and 15 were owner claims. Both
remaining totals reached zero. The first 32 retained their LP and royalty
rights. This required capable owners. Review [rejected payments](OPERATOR_MANUAL.md#resolve-a-deferred-contract-payment)
for each real receiver before relying on recovery.

## When a payout block changes

If a previously successful receipt disappears, freeze the payout queue.
Preserve the transaction hash, receipt, block hash and governance sender history.
A missing receipt can also mean provider failure or pending inclusion. A receipt
from a discarded block cannot settle a debt on the replacement branch.
Follow the [distribution recovery procedure](OPERATOR_MANUAL.md#recover-a-replaced-payout-block)
before preparing another payment. Never use a receipt count as a list of IDs.

## Check payouts across governance changes

Use [schema 2 reconciliation](OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment)
with the current policy. Label each direct governance hash `--batch`
and each direct owner fallback `--owner-claim`. Both count toward the
same 32-hash limit. Review at the confirmed receipt block. Compare the
historical sender, payment recipient and current NFT owner separately.
When retiring a wallet, preserve its signed history and receipt references.
An outgoing governor gets no new authority from a historical receipt.

Use `--inventory-only` to reconcile a Ready exit under contract governance.
It provides balances and positions without a retry list. Verify wrapper
transactions separately, including the inner calls. Normal preparation
still rejects contract and delegated wallets. If history is unavailable,
an inventory can measure the debt but cannot resolve a pending transaction.

A silent suffix can result from low gas. A missing event for an NFT
known to be owed before a later reported ID in that batch cannot.
Stop on `missing_payout_event` or `conflicting_receipt_history`, retain
the evidence and check canonical receipts and logs independently.
Re-read paid flags and remaining backing before resuming.

## Check a confirmed payout interval

The [offline checker](../scripts/check-principal-interval.py) compares two
reviewed schema 2 Ready reports with a separate capture. Run from the
matching checkout. Keep private captures and wallet journals separate.
Begin with a confirmed inventory before the first payment you want to check.
End with a later confirmed inventory that lists **every successful direct
payment call within the interval**, including zero-event calls. Use
`--batch` and `--owner-claim` on the reconciler for that ending report.
For a confirmed revert, investigate the failure separately and include its
hash only in the interval check. Never classify a pending hash as reverted.

~~~sh
python -I -B scripts/check-principal-interval.py --before START.json --after END.json --history PRIVATE_DIR
~~~

For each block **after** START through END inclusive, save these independent
RPC `result` values as JSON in `PRIVATE_DIR`. Use decimal heights for filenames,
canonical lowercase hexadecimal on the wire and the reviewed Migration address.
Check the source chain, both anchors and finality independently.

| Private filename | Evidence |
| --- | --- |
| `N.block.json` | `eth_getBlockByNumber` for height N with full transactions. |
| `N.header.json` | The same height from an independent source with transaction hashes only. |
| `N.logs.json` | `eth_getLogs` by exact block hash and Migration address. Include both `PrincipalPaid` and `PrincipalDeferred` in a single topic-zero OR filter, in order. Save `[]` for no matches. |
| `0xHASH.json` | Full `eth_getTransactionReceipt` result for each direct `distributePrincipal` or `claimPrincipal`, including silent successes and reversions. |

Use the `PAID` and `DEFERRED` topics from the matching
[reconciler](../scripts/reconcile-principal.py). Repeat `--reverted 0xHASH`
on the checker for each reviewed status-zero direct call. It must have no
logs and cannot reduce any debt. The checker compares ordered blocks, calls,
receipts, recipients, individual allocations, paid flags and both remaining
totals. An unpaid NFT can transfer between reports. A later owner can never
collect a previously paid pair again.

Stop on omitted calls, unmatched events, contradictions, gaps or changed
anchors. Recheck the independent sources, original wallet records and each
inclusion before a new inventory. Use up to 128 blocks, 4,096 transactions
and 32 direct hashes including reverts, with 512 KiB per file and 16 MiB
total. Keep adjacent captures with a shared end/start inventory. A missing
boundary or oversized block needs separate review. Never truncate a capture.
Keep the two report digests and `history_sha256` with the evidence. The
latter hashes the filename-to-digest map for all consumed history files.
Each digest uses the reviewed canonical JSON encoding and SHA-256.

This evidence depends on complete independent records. It cannot detect
colluding or identically incomplete providers, pending sends, or silent
internal calls. Any payout event from an unsupported wrapper requires
separate review. The output authorizes no transaction and extends no expiry.
Use fresh confirmed reads and simulation before each new payment.

The [isolated six-block check](../evidence/v12-keeper-wakeup-20261231/PAYOUT.json)
compared 1,000 positions before and after two transfers, three governance
calls and one direct owner fallback. Three more NFTs received both assets.
One receiver deferred twice and still had its full pair owed. All four
omitted-call controls stopped review, even when the missing transaction
succeeded without emitting a payout event. The [exercise](../rehearsal/popl-integrity/payout_interval.py)
read one disposable node through separate queries. Production needs
independently verified captures.

## Verify the unsigned preview

For each closed bucket, read `bucketSettlement(bucketId)` at the same confirmed
hash as the NFT, ownership, custody and exit phase. Use integer shares and
separate raw ETH and ZZZ totals. If the total shares are T, the shares already
assigned in that bucket are P and the NFT adds S, its amount for either asset A
is `floor(A × (P + S) / T) − floor(A × P / T)`. Advance in mint ordinal order,
including dormant zero rows. Never divide by holder count or rarity.

The unsigned allocation review exposes
`controls.selected_ordinals[].expected_principal_raw` as two decimal strings,
ETH wei first. Compare with the confirmed rows. The last allocation must exhaust
both assets and shares. In Ready, retain the requested payout order. Distribution
checks can reconstruct exact amounts for a fully covered bucket and known global
endpoints. A middle row without its preceding shares may be either adjacent
integer. Require the complete prefix to resolve a one-unit discrepancy. Check
paid rows against funds spent and unpaid amounts against remaining backing.

A changed owner, cursor or block, contradictory same-gas result or unexplained
balance stops approval. Rebuild the review and simulate with the actual sender.
A simulated count never identifies which NFTs were paid. Reconcile each receipt
and current ledger before another batch, including failures and owner fallback.
The shared preparation checks do not qualify a V12 host or authorize exit.

The accounting7 API verifies closed-bucket counters and individual bounds,
with exact cumulative reconstruction when all assigned shares are present.
It uses one same-block settlement read per distinct allocated funded bucket,
up to four per request. A refusal is unavailable data. Never present it as zero.

For a lost progress list or partial batch, use the [restart procedure](OPERATOR_MANUAL.md#resume-an-interrupted-holder-return).
The [continuous rehearsal](../evidence/popl-continuity-20261218/EXIT.json)
reconstructed all 1,000 records after 320 payouts. A receiver rejected payment,
then transferred the NFT. The next owner received both principal assets once.
A permanently incompatible owner can still require the owner fallback.

## Rights and authority

Governance may irreversibly end LP activity. Holders cannot redeem principal
during normal operation. After exit starts, minting, activation, growth,
rebalancing, resume and new LP deployment cannot reopen, even after unpause.
NFTs remain transferable; activated rarity weights keep sharing future royalties
actually received. Previously earned LP rewards and royalties remain claimable.

Each NFT receives its proportional share of the **actual ETH and fixed ZZZ**
returned by its shared bucket, not an individual Uniswap position NFT or a
guaranteed historical USD amount. Ordinary same-pair moves and reversible
parking remain before exit. Production LP admission is native ETH/fixed ZZZ
only, preventing admission of a future pair incompatible with holder return.
Earned-reward conversion venues remain separate from LP admission.

| Included in principal return | Preserved separately |
| --- | --- |
| Actual LP close proceeds and attributed idle | Already earned individual and collective LP rewards |
| Compounding already deployed and pending 5% compound reserve | Royalties and future royalty receipts |
| Every allocated raw unit, without an operator remainder | Designated 5% buyback reserve, reward dust, quarantines and unsolicited prefunds |

Final closing harvests fees first and applies the unchanged 80/10/5/5 split.
Pending compound joins principal; earned rewards do not. Shares, membership
and royalty eligibility remain recorded to preserve old entitlements. Each
bucket stops earning LP fees when closed; all LP earnings end after the last
close. Paying old rewards or converting their currency is not new LP income.

## One wallet can own several different NFTs

The settlement ledger is per **NFT ID**, not per wallet, rarity or visual tier.
A wallet can own dormant and activated NFTs at different tiers/rarities, with
different contribution/top-up histories. Its received principal is the sum of
its NFTs' exact ETH and ZZZ allocations. Dormant NFTs with zero shares receive
no principal. Rarity affects the separate royalty ledger, never this allocation;
evolution is a display of LP value, not a different principal multiplier.

A prior reward claim does not reduce that NFT's principal. A transfer moves that
NFT's unpaid principal and unclaimed reward rights to its current owner; it does
not move another NFT's rights. Paid status is per NFT, so repeat batches do not
pay again even when many listed IDs have the same beneficiary.

Governance must complete all closing, allocation and payout batches. Normal
accepted payments need no holder transaction. A rejecting receiver remains
backed for retry/owner fallback; this is not a universal delivery guarantee.

## Prepare each step without signing

The [typed management preparer](MANUAL_LP_PREPARATION.md#custody-and-terminal-management-selections)
supports one exact `collective_exit_begin`, `close_bucket`, `allocate_principal`
or `distribute_principal` selection. It authenticates current accounting7/
custody5 runtime/lifecycle/governance and backing at two pinned snapshots,
fetches current inputs, and simulates unchanged calldata and gas. It supports
direct empty-code governance wallets only; it constructs no multisig envelope.

Explicit begin confirmation acknowledges terminal shutdown; it does not approve
later calls. You supply raw total-principal close floors, ordinal maximum or
exact NFT IDs. Close floors are uint256 and may explicitly be0/0; the tool never
chooses or weakens them. No other recipient, token conversion or holder-reward
claim enters this flow. Existing earned rewards stay separate.

The management policy uses reviewed full25% estimate headroom. Distribution uses
the explicitly configured block-bounded gas budget, because an estimator can
succeed cheaply after the contract's gasleft early break. A simulated payout
count can be partial and is not a paid-prefix or per-NFT success proof. Inspect
actual `PrincipalPaid`/`PrincipalDeferred` and `principalOf`, then prepare only
your next explicit selection. No automatic queue, governance signer, retry or
journal adoption exists. The gas payer is your submitting governance wallet.

Begin/allocation/distribution have **no on-chain deadline**: their `expires_at`
is only an off-chain artifact boundary. Allocation uses the cursor, and direct
payment uses the actual current owner, at inclusion. Those can move after the
last read. Any observed control/progress/ownership change during preparation
requires a new review. Every prepared artifact remains not approved/not ready;
your actual wallet must revalidate before signing. A rejected or unavailable
review changes nothing. [Source verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-management-20261109/REVIEW.md).

## Guarded V12 holder rehearsal

In the [1,000-owner check](../evidence/v12-lifecycle-20261213/MAXIMUM.json)
both positions closed and governance allocated every raw ETH and ZZZ unit
in 32 batches. The [reverse-order payouts](../evidence/v12-lifecycle-20261213/PAYOUTS.json)
matched each of 1,000 distinct owners and both remaining totals reached zero.
The [mixed-owner check](../evidence/v12-lifecycle-20261213/TERMINAL.json)
also covered a dormant NFT, a transfer after allocation, rejection by a
receiver, owner fallback and a batch that stopped without an event.

The [four-bucket run](../evidence/popl-four-20261230/INDEX.json)
kept 17 positive and 983 zero allocations separate. Across all 34 projected
distribution calls the padded estimate was lower than the trace at the
reviewed call budget. The maximum padded estimate was 94,333 gas, versus a
peak trace of 737,506. These figures describe a sparse local case only.

At [full population](../evidence/popl-dense-20261230/INDEX.json) all 1,000
NFTs had different positive shares, 250 per funded bucket. All five positions
closed. The [operator inventory](OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment)
found 616 outstanding after 384 payments. All 32 projected payout calls used
more gas than their padded estimates. The peak trace reached 2,040,531 gas.
In a separate isolated receipt check a successful 100,000-gas call paid
neither selected NFT. Both stayed fully backed. Always separate a deferred
receiver from an ID with no payout event. Confirm unpaid units from the ledger.

For large inventories, [the optional page reader and payout planner](OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment)
retain the same per-NFT tests. The planner bisects partial simulations. An
unpaid ID with no progress stays owed even if other IDs succeed. Verify actual
events and re-read the ledger before each new selection. The principal tools
have no effect on reward or royalty claims.

[Resume a partially paid exit](OPERATOR_MANUAL.md#resume-an-interrupted-distribution)
from the confirmed per-NFT ledger. In the [isolated continuation](../evidence/popl-complete-20261230/INDEX.json),
384 NFTs were already paid. Five restarts, four transfers and one deferred
payment later, the other 616 were paid across 21 governance payout calls.
A receipt can include both successful and deferred payments. Review each
outcome before preparing another batch. A receiver that continues to reject
payment can still leave its pair outstanding.

**A successful estimate can cover zero payouts.** Estimates ranged from
63,178 to 75,466 gas. The largest completed payout trace used 3,609,243.
The simulation used the reviewed 24M ceiling for each distribution and
kept the block and fee checks separate. Use the actual bounded governance
wallet simulation before approval. Do not substitute a trace for the fee
estimate or lower the budget to the first successful estimate. If the
configured budget is insufficient, reduce the batch and review again.
After interruption check pending hashes, confirmed receipts, current owners,
each unpaid ID and both remaining totals before preparing any retry.

The [claim branch](../evidence/v12-lifecycle-20261213/REVENUE.json) verified
32 mixed entries, repeat protection and 1,501 new wei across 1,500 royalty
tickets. The [reserve branch](../evidence/v12-lifecycle-20261213/RESERVE.json)
burned ZZZ directly and through an ETH purchase while preserving unpaid
principal and LP reward backing. Both branches start before any direct payout.
Those closes had zero final fees. A [separate market branch](../evidence/v12-lifecycle-20261213/CLOSING_FEES.json)
traded into the residual and back to the original spot. Both assets had
new fees even at that same price. Reconcile each receipt plus prior dust
in groups of 20 raw units. Allocate 16 to individual rewards, two to
collective rewards, one to returned compound principal and one to buyback.
At the final barrier, the last 9 wei and 17 raw ZZZ units went to incumbent
individual rewards. After principal settlement the new owner of a transferred
NFT claimed both LP currencies. Check actual operator overhead and fees
separately.

## Operator procedure

1. Verify accounting7/custody5/portfolio2 runtime pins, fixed ZZZ, chain, governance and
   canonical operating state. Inventory all historical buckets and NFT ordinals.
   Stop/reconcile pending keeper work using its original journal; never reset
   or repeat an unresolved transaction. Review the permanent shutdown decision.
2. Pause ordinary operations and call
   `Migration.beginCollectiveExit(reviewHash)` as governance. It validates all
   funded buckets before setting the irreversible `Access.lpExitStarted` lock
   through the Vault's reentrancy barrier. Guardian pause alone cannot start exit.
   At least one bucket must be funded. Read `settlementBucketCount()` and
   `settlementBucketAt(i)` for zero-based indices at a confirmed anchor.
   Skip unused reservations. Reconcile any previously closed snapshots.
3. Simulate/call `closeBucket(bucketId,minimumETH,minimumZZZ,deadline)` for every
   snapshotted bucket. The operation harvests/closes both actual main/residual
   positions; no auxiliary may remain. Minimums are raw **total principal** including idle and
   pending compound; deadline is at most ten minutes. No swaps or USD oracle
   reads are required. Venue checks, exact deltas and minima remain. A failed
   transaction leaves that bucket unchanged; earlier closes stay closed. Repair
   the dependency/minimum issue and review again. There is no aggregate 3% USD
   promise on this raw return. Deliberate zero minima accept zero returned value.
4. Once `remainingBuckets=0`, governance calls `allocatePrincipal(maximum)` for
   1-32 immutable mint ordinals per transaction until phase `Ready`. Dormant NFTs
   receive nothing. Cumulative share apportionment assigns every raw unit in
   deterministic order; final totals must reconcile every bucket's shares and
   outputs. Transfers do not change ordinal order or shares.
5. Governance submits `distributePrincipal(nftIds)` for 1-32 IDs per transaction.
   Each current owner is read on-chain; the caller cannot redirect funds. The
   operator can run these batches without holder action. Gas is separate.
   Each payout is isolated and gas-bounded. A low-gas batch may stop early:
   inspect `PrincipalPaid`, `PrincipalDeferred` and `principalOf(id)`, then retry
   unpaid IDs. Do not assume every submitted ID was paid.
   The loop can break below `payoutGas + 60000` without emitting a deferral.
   In Ready, a paid entry must have at least one positive original leg. A zero
   allocation stays unpaid and requires no retry. A single positive leg is valid.
   Compare `claimablePrincipal(id)`, both remaining totals and the final receipts.
   Refuse inconsistent data even if the global amounts balance.
6. If a receiver rejects payment, its complete ETH+ZZZ payout reverts and stays
   backed; other owners still receive theirs. Retry, or the actual current owner
   calls `claimPrincipal(nftId,recipient)` for a compatible recipient. ERC721
   approval grants no redirect authority. The owner fallback is available for any unpaid positive allocation in Ready without waiting for a failed payment.
7. Reconcile all allocations, payouts, remainingETH/remainingZZZ and actual
   backing. Unsolicited prefunds stay excluded and have no sweep. Continue NFT
   ownership, future royalty receipts and existing reward/royalty claims.

Fresh custody5 restricts both allocation and direct payout batches to governance,
with authority rechecked after the batch's external calls. The governance wallet
submitting each batch pays gas; holders need no action for accepted direct payouts.
Keep `principal_distribution` disabled in the ordinary keeper. Custody5 source
rejects an enabled keeper payout job; do not load the governance key onto its server.
Historical custody4 deployments retain their original permissionless batching and
keeper configuration. Existing journals must be recovered in their own profile.

**Reward claims are separate.** Current owners may still call Rewards/RoyaltyRewards
or the fixed ClaimRouter to claim their earned balances, before or after LP exit.
Governance cannot claim another owner's rewards or redirect their principal fallback.

## Principal when contracts already hold extra funds

The [RC1 prefunding check](../evidence/popl-offline-20261231/VAULT_RC_INTERLEAVED.json)
introduced unrelated ETH and ZZZ on 11 addresses before trading, two-leg
harvesting and compounding. The LP books matched the clean control.
A further trade left uncollected fees on both positions at closure.
Governance's close reverted when either minimum exceeded real principal
by one raw unit, even with ample surplus. The exact close succeeded.

For each currency reconcile both legs' withdrawn principal, attributed
idle and the released compound amount, including the final harvest's
compound share. A direct prefund contributes zero. The [fee rules](ECONOMICS.md#direct-prefunds-and-final-dust)
explain where the remainder goes.

The example allocated and distributed in 32 batches each. All 999 active
NFTs received exact shares. One transfer after allocation redirected only
that NFT's payout to its new owner. The dormant NFT received nothing.
Replaying the final batch paid nobody. Total principal was
43,209,025,545,374,273,691 wei and 22,591,549,675,073,798,098,696 raw
ZZZ units. Both outstanding counters reached zero while the original
prefunds remained separate. The check used a 24M simulation allowance.
Do not size live calls from the measured trace or assume every recipient
will accept payment.

## Rewards while principal distribution continues

[One Ready-state rehearsal](../rehearsal/popl-offline/rc_exit_claims.py)
paid nine ETH and ZZZ principal pairs through governance. While further
payouts were pending, one wallet holding eight paid NFTs could settle
32 distinct reward entries. They included LP ETH, explicit LP ZZZ
recovery and original-currency royalties. Paying rewards preserved the
paid principal flags and remaining backing.

Two separate branches reached the same final books. Transferring one NFT
invalidated the old claim. Its new owner took four entries and the former
owner took 28. When the last token failed instead, the entire attempted
batch reverted. The owner could settle 31 healthy entries and recover
the last one later. The [claim budgets](ROBINHOOD_GAS.md#rc1-allowance-mode-and-claim-recovery)
apply to these direct calls only. None of these actions repeats a
principal payment or requires finishing all other payouts.

## Reconcile deferred payouts over time

For each deferred ordinal, keep its original ETH and ZZZ allocation, payment
flag, recipient at payment and receipt. Resolve uncertain attempts before
another batch. Re-read the current owner after each transfer. Pay an unpaid
right only once through governance retry or the authorized owner fallback.
Check both principal remainders against the sum of still-unpaid allocations.

In the [35-day RC1 rehearsal](../evidence/popl-offline-20261231/VAULT_RC_ALERTS_AND_PAYOUTS.json),
one wallet rejected two payouts. After a transfer, one NFT's new owner
received the retry. The other settled through owner fallback. All 999 active
NFTs received principal and one dormant NFT received none. The 4,000 later
checks cover LP ETH, LP ZZZ and two royalty currencies per NFT. A week-long
token outage left its rights backed. A receiver returned one wei from a
three-wei royalty payment. Count the return as a new receipt once, separate
from both the gross payment and principal. Check remaining rewards even when
principal is fully paid.

## Verify post-exit entitlements

[RC1 settlement](../evidence/popl-offline-20261231/VAULT_RC_SETTLEMENT.json)
closed both positions in one logical bucket. Governance distributed
principal in 32 batches covering 1,000 NFTs. All 999 active NFTs received
one principal payout and the dormant NFT received none. One NFT changed
hands before and after payment. Only its owner at payment received
principal. The subsequent owner retained the NFT's unclaimed rewards.

After 30 simulated days, the 999 eligible NFTs settled four balances
each. These were previously earned ETH and ZZZ LP rewards and original
ETH and ERC20 royalties, including new receipts after exit. All 1,499
weighted royalty tickets and the four final liabilities reconciled.
The 3,996 individual reward claims were separate from the automatic
principal payments. This exercise used synthetic assets and does not
establish successful delivery to every contract wallet. Follow the
[operator checks](OPERATOR_MANUAL.md#verify-rewards-after-principal-distribution)
for each actual payment and any deferred payout.

## Restore a reserve swap venue after exit

After `exitPhase=Ready(3)`, all LP is closed and principal allocated; owner
payouts may remain pending. Governance can validate/re-enable an ETH/fixed-ZZZ
venue with `PoolRegistry.configureNative(fullConfig)` and
`depositsEnabled=false`. Closing/Allocating and deposits-enabled terminal
configurations reject. Full runtime/PoolKey/feed/asset/parameter checks remain.

This is reserve execution policy, not new principal custody: it cannot restart
minting, activation, growth, LP maintenance or principal return to a pool.
FeeController buyback funds remain separate from Migration-held principal.
Admission neither swaps nor pays anyone. To burn reserves, select/review the
keeper buyback job's pool, preserve pending work during controlled config reload,
and unpause ordinary operations if appropriate. The existing keeper grant,
budgets, prices, execution floors and actual fixed-ZZZ burn still apply. Unpause
does not reverse `lpExitStarted`. [Exact operator steps](OPERATOR_MANUAL.md#restore-a-buyback-venue-after-collective-exit).

## Transfers, status and recovery

`exitPhase`: Operating0, Closing1, Allocating2, Ready3. Accounting6 retains
`PositionStatus.Exited=5`; historical profiles keep their original meanings.
Closed NFTs show known zero attached LP and terminal `LP exited` metadata,
while remaining activated for royalties. Principal return is separate from
claimable rewards and generated-fee history; it is not new income.

The beneficiary is ERC721 ownerOf, which can be an escrow or smart contract,
not necessarily its beneficial user. Inventory contract owners before shutdown;
accepting ETH/ZZZ does not prove a contract can later release them. There is no
operator override to infer another recipient.

Unpaid principal follows the NFT's current owner. After payment a transfer does
not create a second payout. A sale-time estimate is not a guarantee of unpaid
principal at transfer time. NFT transfer callbacks cannot bypass paid markers.

Whole-collection canonical preparation/handoff is permanently blocked after
exit starts: the replacement importer does not carry this terminal principal
ledger and must not silently reopen LP, even after everyone is paid. A future
royalty-only successor needs separately reviewed implementation/schema support.

All snapshotted buckets must close before distribution becomes Ready. Losing
governance access or an irreparably broken venue/token during Closing can block
progress, including healthy buckets awaiting global reconciliation. There is no
unsafe administrator bypass or promise of recovery from any dependency failure.

Immediate governance configuration and reviewed successor-code approval remain
separate trust boundaries before exit; removing custody-address exits does not
prove every future approved replacement honest.

Native receivers may reject ETH; ZZZ transfer faults, token behavior, venue
outages and insufficient gas can still delay closing/payment. Exact checks fail
rather than erase liabilities. There is no automatic resend, swap fallback,
operator custody address, recovery-to-pool ingress or bridge.

Use [accounting7](POSITION_V7.md), [function reference](CONTRACT_FUNCTIONS.md),
[project Todo](../TODO.md#tasks-by-area).
Existing Anvil/NFTs/LP/journals, popldemo and the accounting3 poplint artifact stay
unchanged. Website payout controls, actual inventory/service acceptance,
target-chain rehearsals and independent review remain release tasks. No public
deployment, sealing, transaction or service rollout is authorized by this work.
