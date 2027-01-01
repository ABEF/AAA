# Marketplace royalty settlement: original currencies

The fixed-artwork V12 candidate retains the `activation-bitmap-20261202`
factory payload7/allocation2 with constant-size receipt credit, a four-word enrollment bitmap,
full uint256 birth coefficients and exact original-currency rights. Private round
books compact223 coefficient bits with a full256-bit spill;16-bit count/weight/
cursor fields remain bounded by1,000 NFTs/3,000 tickets. Checked monetary
liabilities, one-hour opening and faulty-currency cohorts are unchanged. Use NEW
matching source/runtime/read-policy pins; version numbers alone do not identify
private storage. [Current source and real-control scope](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-real-contract-composition-follow-through).

Frozen [Factory6/payload6](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-final-six-20261118/REVIEW.md)
uses its original enrollment array. Never reinterpret its raw slots as bitmap
state. Earlier Factory5 creation bytes and [round-book evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/royalty-rounds-20261118/REVIEW.md)
retain their original scope. The legacy12M default remains; the selected non-live
[32M contribution candidate](../config/activation-gas-32m.candidate.json) retains
full20% padding and requires explicit adoption. The50,000gas activation-only
balance read,1M complete sync and read-plus120k funding proof remain unchanged.
No conversion, mandatory pre-sync or royalty keeper worker is added.

All13 historical controlled F6 cold calls fit20M with full20%; worst16,460,899
raw/19,753,079 padded. They cover16 ERC20s plus ETH and one main LP. The subsequent
four real-control bitmap cases cover64 ERC20s plus ETH and two LPs under their
separate32M/full20% profile. Neither scope qualifies every state/currency, real
tokens/markets/providers/fees, operating adoption or independent release approval.

The [fixed-artwork candidate](POSITION_V7.md) uses **royalty settlement4/recovery2**,
accounting7/LP-allocation1/custody5/Entry3, mint3, canonical V12 and schema17.
The mint2/V10 and accounting6/V8/schema15 profiles retain their separate identities.
User decision5November2026: holders claim each royalty currency as received.
**No royalty swap, unwrap, converter binding, price-feed dependency or keeper
conversion job remains in this fresh ledger.** LP reward conversion is separate.
Existing runtimes/journals retain their original profiles. Production NOT APPROVED.

## Initial activation window

The [sale-close/window procedure](ROYALTY_LAUNCH_WINDOW.md) is part of this fresh
release: governance configures the final OpenSea sale end; royalties stay locked
through the next1hour. Admitted receipts accumulate separately in openingPool,
then become allocatable to NFTs activated strictly before the deadline. The next successful synchronization or holder claim materializes that allocation; passage of time does not submit a transaction.
Late activations earn future receipts only. Zero initial participants leaves
funds unallocated for explicit governance allocation. LP claims are independent.
Unconfigured mint end rejects minting/royalty claims. No keeper is required.

### Changing the final sale end

Pause minting before an approved extension. Submit it early enough for
`NFT.setMintEnd(newEnd)` to execute by the **old** final second, inclusive.
The new end must still be in the future. Use Unix seconds that fit the
public stage's uint48. Recheck `mintEndRevision()` and `royaltiesOpenAt()`
on the royalty ledger. Follow the [sale procedure](ROYALTY_LAUNCH_WINDOW.md)
to update the mint helper and actual SeaDrop stage. Before resuming, compare
`mintConfig().publicEnd`, SeaDrop's `getPublicDrop(NFT).endTime`, the
ledger's `mintEnd()` and the published checkout. They must agree. Refresh
outstanding reviews. An old deadline or a pause never extends a sale by itself.

The replacement cutoff is the revised final second plus 3,600 seconds.
An activation exactly at cutoff earns only subsequent income. The first
successful synchronization of an admitted opening currency uses the timely
cohort, even if a read fault delayed that currency beyond cutoff. Review
`InitialRoyaltiesAllocated` for its amount, cohort count and weight. Do not
reclassify that opening balance as unallocated during an outage.

In the [isolated partial sale](../evidence/popl-offline-20261231/OPENING.json),
20 NFTs sold. Three timely activations had weights 2, 1 and 3. A fourth at
cutoff received no opening units. The first three shared 13 wei and 17 token
units. After seven more units of each currency and a transfer, nine claims
settled all 20 wei and 24 token units to the respective current owners.
This exercised local call projections with a simulated token fault. Live
checkout, actual token behavior and confirmation timing remain open.

`allocateAllUnallocated(asset,reviewHash)` distributes every eligible unallocated
whole unit of one admitted currency at current active weights. It cannot spend
the locked initial pool, earned backing, LP funds or another currency.
Constructor/preadmission prefunds retain their separate review/allocation rule.

Governance can increase operating ERC20 capacity from16 up to64 using the NFT
wrapper after a measured gas/service review. Exact entitlements remain; no
unlimited external-call loop or deferred-by-default enrollment is introduced.
The hard ceiling is not target-chain qualification or a universal-token promise.

## Accepted direction

Configure OpenSea creator earnings to `NFT.royaltyRewards()`, not a personal
wallet. Paid royalties arrive at that contract through marketplace settlement;
there is no separate OpenSea claim. ERC2981 requests5%, it does not enforce payment.
Verify actual Robinhood listing/offer/checkout transfers before release.
[OpenSea settings](https://support.opensea.io/en/articles/8867026-how-do-i-set-creator-earnings-on-opensea),
[ERC2981](https://eips.ethereum.org/EIPS/eip-2981).

Native ETH remains ETH. WETH remains WETH, USDC remains USDC, and each other
reviewed admitted currency remains itself. Only ETH/fixedZZZ are contribution
inputs; royalty admission does not change that pair. All distributable royalties
use activated Commun1/Rare2/Legendary3 weights, independent of LP size/evolution.
The LP80/10/5/5 allocation does not apply to royalties.

## Per-currency accounting and outage boundary

Each currency has independent accounted backing, liabilities, unallocated units,
eligible cohort, GCD-normalized ticket books and per-NFT whole-unit rights.
Use [exact allocation](EXACT_ROYALTY_ALLOCATION.md); prices and token tickers are
not accounting inputs. The current owner inherits all unpaid rights on transfer.
New activations settle readable currencies to incumbents before joining. A
growth contribution does not add another royalty weight.

A supported currency fault in a sufficiently funded isolated call can defer that currency while activation continues. Insufficiently funded partial frames and other invalid conditions revert activation to preserve entitlements. Claims selecting only healthy currencies remain separate from failed-currency claims.
Its earlier eligible cohort remains entitled to unseen receipts. Once readable,
`sync(asset)` settles those receipts first, then enrolls waiting NFTs for future
receipts. This is sampled balance accounting, not reconstruction of every payment
time during an outage. Review `eligibleFor`, `eligibleCount`, pending/accounted
balances and the deferred/recovered events. Anyone may call healthy `sync`;
operators can do so after a currency recovers. No conversion worker is required.

The [real-control fault and aged-state qualification](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-faulty-currency-recovery-and-aged-accounting)
checks old-cohort-first recovery, all64 optional-currency faults, growth without
reenrollment, actual selected claims/transfers and full-width arithmetic. Its
finite source/fixture/capture limits do not establish universal-token support.
See the [operator outage procedure](OPERATOR_MANUAL.md#royalty-currency-outage-and-recovery).

Fresh royalties have no scaled fraction/index reserve: all allocated raw units
are assigned to eligible tickets. Fresh7 LP rewards use separate exact-unit trees; fresh royalty allocation2 uses round books; historical royalty/LP fractions retain their old rules. Taxed/rebasing/blacklisted/unreadable tokens are
not universally supported. Review conventional exact-transfer token behavior.

## Distinguish a deficit from a new receipt

A readable token balance can fall below the amount already owed. In that
case `fund` can fail at its initial synchronization. A later receipt can
restore backing without adding distributable income. A token can also
return success without actually paying the holder. [Check both balances,
separate affected claims and reconcile recovery](OPERATOR_MANUAL.md#separate-missing-royalty-backing-from-new-income).
Keep each currency's ledger intact through any ownership change.

## Operator procedure

| Action | Exact call/config | Verify |
| --- | --- | --- |
| Admit currency, including after seal | Governance `NFT.addRoyaltyAsset(TOKEN_ADDRESS)` | Exact token/behavior/code/metadata, current capacity and AssetAdded. Native ETH is already admitted. No route/oracle is needed merely to claim. |
| Inspect entitlement | `RoyaltyRewards.claimable(NFT_ID,ASSET)` | Raw units, current NFT owner and currency-specific eligibility; ETH uses address zero. |
| Synchronize a healthy currency | `RoyaltyRewards.sync(ASSET)` | Real receipts and waiting-cohort enrollment, without payout or swap. Faults revert that currency's call. |
| Claim one currency | Current owner `RoyaltyRewards.claim(NFT_ID,ASSET)` | Owner receives the same asset; only its selected liability decreases. No token approval is needed. |
| Claim LP plus several royalty currencies | Owner `ClaimRouter.claimBatch([(NFT_ID,ASSET,false/true),...])` | At most32 NFT/asset/ledger entries, no duplicates. `false` LP, `true` royalties. Every NFT must belong to caller. |
| Recover unallocated receipts | Governance `allocateUnallocated(ASSET,RAW_AMOUNT,REVIEW_HASH)` | See restricted allocation below; no conversion, recipient or price arguments. |
| Configure API | `royalty_reporting: {schema:5, converter:null}` | Exact runtime and ROYALTY_SETTLEMENT_VERSION4, separate raw balances, unavailable prices never guessed zero. |
| Configure fresh keeper | `royalty_settlement_version:4`, omit royalty_conversion or set only `{enabled:false}` | No royalty swaps/unwraps. LP conversion remains separately opt-in. Preserve legacy pending recovery under its original runtime/config. |

One failed selected payout reverts the entire router batch. The opt-in
[claim planner](CLAIM_PLANNING.md) prepares one bounded executable batch and
reports every blocked/unresolved selection; it never silently discards one.
Simulate exact claims;
review healthy currencies separately if another is broken. No automatic skipping,
swapping or sending to an operator wallet occurs. Claims retain their own pause/
canonical/current-owner guards. Terminal LP exit does not end royalty eligibility.

Before admitting a new currency, prepare its reviewed API asset descriptor and
website reward_assets entry, then qualify that coordinated configuration rollout.
An on-chain admission does not reload a server or populate client metadata.
No USD feed is required for the raw claim; missing USD prices stay unavailable.
In schema17, declare an admitted non-ETH royalty currency's strategy as
`claim_original`. A royalty-only token may explicitly have `price_policy:null`;
token identity/decimals/transfer-behavior/admission checks still apply. ETH, ZZZ,
LP reward assets, contribution assets and conversion sources retain required
independent price policies. The observer uses the same narrow distinction.

## Check backing before recovery

[Review every configured currency](OPERATOR_MANUAL.md#check-royalty-backing-by-currency)
at one confirmed block. Compare credited liabilities, unallocated units,
opening funds and the raw balance even when `pending` is zero. In the
[RC1 exercise](../evidence/popl-offline-20261231/VAULT_RC_REWARDS.json),
all 65 ledgers held opening funds just after the deadline. The token at
index 18 still answered a direct balance query while refusing the ledger.
A successful external read alone cannot establish that the ledger can settle.

In a separate partial sale, zero NFTs qualified at opening. The first
activation at the exact cutoff received no opening credit. Governance
allocated 9 of 21 unallocated wei across two NFTs. Another NFT activated
before the remaining 12 were allocated. The second allocation used the
new weights. The first credits stayed intact. The exercise settled 27 wei
and 24 raw token units in total, including later income.

## Unexpected currencies and unallocated recovery

`ROYALTY_RECOVERY_VERSION()==2` identifies original-currency allocation, not the
old six-argument recovery1 swap. Review the receipt's provenance and classification.
For an unsupported token, review/admit it first; its existing balance is recorded
as unallocated. Admission is append-only: operating capacity starts16, governance can increase it up to64ERC20 currencies plus
ETH. Do not fill slots with spam. No unlimited-token guarantee or arbitrary sweep
is introduced; full capacity/unconventional tokens remain explicit release risks.

Governance calls `allocateUnallocated(asset,amount,reviewHash)` only when sealed,
current canonical state0, unpaused/no preparation, with active rarity weight.
The asset must be admitted, amount positive and no greater than `orphaned(asset)`
after synchronizing pending receipts; reviewHash is a nonzero reviewed-operation
fingerprint. Exact inputs are in the Operator call tables. Earned/deferred ticket rights are excluded; no earned unit is reclassified as
unallocated. Historical fractional reserves and fresh7 exact LP books keep
their separate rules. No price, approval, route, deadline,
converter or external beneficiary is involved.

The amount moves from unallocated backing to liabilities in the SAME currency;
accounted backing stays unchanged. It joins the current GCD-normalized rarity-ticket book under
the user's separately approved recovery rule. Verify
`UnallocatedRoyaltiesAllocated(asset,amount,activeWeight,reviewHash)`, unchanged
token balance and correct orphan/liability/ticket-cursor changes. Holders later claim
normally. Success is irreversible; failure reverts, leaving backing intact.

<a id="late-receipts-after-retirement"></a>

## Late receipts and historical profiles

Authenticated retirement can still `forwardLate(asset)` only to the fixed immediate
successor, never a selected custody wallet. That successor separately reviews
admission/allocation. Exact unreadable backing can still block handoff.

Legacy conversion/recovery1 events, readers and tests remain explicitly historical;
they do not enable swaps on settlement4. Fixed-artwork canonical V12 retains the
royalty4 sale/capacity and whole-ticket records, while separately preserving
logical exact LP node records in Rewards' fixed canonical child. It requires the
initial royalty window complete. HistoricalV8 and older record shapes are not
runtime/storage compatibility. Authenticate current hashes/capabilities;
never relabel a deployed contract or rewrite an old transaction journal.

## RC1 opening recovery

The [cold ledger rehearsal](../rehearsal/popl-offline/rc_cold_ledger.py)
started from 999 eligible NFTs of total weight 1,499. In separate simulations
one token or all 64 ERC-20s refused reads from the ledger. The last NFT
activated in each case. ETH remained readable. The affected pending view,
direct claim and bulk synchronization refused while the fault persisted.

After recovery, all 65,000 NFT and currency amounts matched the opening
allocation. Each currency's 2,996 raw units belonged to the original 999.
The entrant received zero of them. In the sampled currency an incumbent
claimed two units. A subsequent receipt of 1,500 units allowed the entrant
to claim one. The remaining 4,493 units matched the unpaid liability.
The [cold estimates](ROBINHOOD_GAS.md#rc1-contribution-and-maintenance-budgets)
cover synthetic, reversible reader failures. Permanent freezes, deficits,
transfer failures and real provider costs require their own checks.

## When two currencies recover at different times

In the [RC1 transfer rehearsal](../evidence/popl-offline-20261231/VAULT_RC_SALE_LIFECYCLE.json),
the last NFT activated six seconds after the opening cutoff while two
tokens refused balance reads. Each had 2,996 opening units owed to the
first 999 NFTs. Three more units arrived in each token after only the
first token had recovered and synchronized.

| Synthetic registry index | Which NFT received the last of those three units | Total received by end of exercise | Paid | Still owed and backed |
| --- | --- | ---: | ---: | ---: |
| 18 | New entrant, already enrolled | 2,999 | 3 | 2,996 |
| 64 | First incumbent, before entrant enrollment | 4,498 | 4 | 4,494 |

Index 64 subsequently received another 1,499 units. The last entrant
earned one of those. The example uses raw units and a specific allocation
cursor. The indexes are fixture labels. Always read the actual asset
addresses and per-NFT balances.

A mixed claim reached payouts of two and one units in the healthy token
before the other token refused a balance read. Both transfers reverted.
The healthy units were paid once in separate successful calls. Across
four transfers, the former owner's stale batch and direct call both failed.
All 2,000 final NFT amounts for these two tokens matched the independent
calculation. [Recover a failed currency](OPERATOR_MANUAL.md#royalty-currency-outage-and-recovery)
without reallocating existing debts.

## Qualification boundary

[Current gas/source evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-final-six-20261118/REVIEW.md),
[historical settlement review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/last24h-audit-20261105/REVIEW.md),
[mixed claims](CLAIM_ROUTER.md), [reporting](ROYALTY_REPORTING.md).
Actual token behavior, marketplace payment, API/site configuration, gas and
independent audit remain open in the [sole task](../TODO.md#task-royalty-eth-settlement).
Source publication does not deploy, seal, change a server or enable public signing.
