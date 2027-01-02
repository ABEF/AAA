# NFT-holder preflight for collection replacement

Moving an NFT to a new collection address can strand it in an old escrow whose
withdrawal logic only recognizes the original collection. The handoff preserves
owners exactly; it does not call receiver hooks or rewrite owners. This procedure
inventories that risk before [whole-collection replacement](CANONICAL_HANDOFF.md).
It does not apply to ordinary LP rebalancing or moving LP between pools.

The selected handoff requires two **same-chain fixed-artwork V12** peers,
accounting7 and mint artwork profile 3. It is available only before collective
LP exit begins. The [terminal ETH and ZZZ return](HOLDER_COLLECTIVE_EXIT.md)
leaves NFTs in place and permanently disables collection replacement.
The inventory cannot authorize an exit, bridge, handoff or owner change.

## Produce a pinned inventory

Use [the configuration template](../config/holder-preflight.example.json). Replace
every null source value with reviewed deployment information: chain ID, exact
confirmed block number/hash, chain-specific confirmation depth, controller/NFT
addresses and their Ethereum Keccak-256 runtime code hashes. Confirmations are an
operating policy, not proof of finality. The tool requires a sealed source in active
or frozen canonical state. Empty/unconfigured templates fail closed.

Supply `destination` with the same four fields as `source`. It can be null
for a preliminary source inventory before freeze. **Frozen scans require
the destination.** Use the [operator procedure](OPERATOR_MANUAL.md#whole-collection-replacement)
to verify both deployments first.

| Snapshot | Required observations |
| --- | --- |
| All scans | Sealed controller bound to the NFT and coordinator, with LP exit unstarted, V12 schema, fixed artwork profile 3 and a nonzero order hash and deployment commitment. |
| Operating source | Access state 0, coordinator phase 0 or 5. A prior attempt ID on the source can remain after an abort or earlier import. |
| Selected destination before freeze | Distinct sealed importer in Access state 2 and coordinator phase 4, unbound handoff ID, same artwork order and exact incoming source. If preparation is active, require the ready notice to match the chain, controller and deployment commitment. |
| Frozen source | Access state 1, active preparation and coordinator phase 8 or 1. The target must still be importing, or already imported in phase 2 after settlement. Check the source's destination, notice and both handoff IDs. |

The [scanner](../zzz_ops/holder_preflight.py) recomputes the frozen ID
from the V12 schema, chain, both controller/coordinator pairs, preparation
hash and destination deployment commitment. It checks each nonzero token
ID in both directions using `tokenAtOrdinal` and `mintOrdinalOf`.
Controller and NFT runtime hashes are configured pins. Compare the
**observed** coordinator hashes, deployments, notice, order, actual grants
and all other dependencies against independently reviewed records. Matching
peers do not establish economic equivalence, backing, finalized history,
a compatible escrow or readiness to commit.

Use freshly collected inventory **schema 2** pages throughout. Old schema 1
files belong with their original tools and cannot qualify V12. Retain them
unchanged. Do not copy their fields or edit their schema numbers.

Provide the read-only RPC URL in `POPL_READ_RPC_URL`, outside Git. The tool never
uses a private key, signs or sends transactions. From the repository root:

```sh
python scripts/inventory-nft-holders.py scan --config holder-preflight.json --first 1 --limit 50 --output holders-001.json
python scripts/inventory-nft-holders.py scan --config holder-preflight.json --first 51 --limit 50 --output holders-051.json
python scripts/inventory-nft-holders.py summarize holders-001.json holders-051.json --output holder-review.json
```

Continue through the actual `minted_count`, up to 1,000. Use the **same explicit
block configuration for every page**. All calls/code reads use its canonical block
hash; the tool rechecks the header and confirmation depth after reading. Each page
is limited to 50 NFTs, 60 seconds, 256 logical calls and 1,024 RPC POSTs. If a slow provider exhausts
the budget, reduce the page size and retry missing pages at the same block. Do not
mix observations from different blocks or select a new block without rescanning.

Pages group observations by owner. The summary rejects duplicate tokens/ordinals,
mixed snapshots, inconsistent owners, invalid delegation designations and
changed checksums, and lists every missing ordinal. Reconcile all token IDs for
each holder even when their NFTs span pages. `complete` means ordinal coverage
only. `release_approved` is always false. Missing coverage remains explicitly incomplete. A failed read writes no
successful page; output paths must be new so failed retries cannot overwrite older
observations. Scan exit 0 means a page was saved. Summary exit 2 means incomplete
inventory or unresolved code-bearing owners; exit 0 only means neither was found.
Exit 1 means the operation failed. **None is release approval.**

## Review transfer permissions on both collections

Run the [read-only approval commands](OPERATOR_MANUAL.md#scan-both-collections-for-transfer-approvals)
from the matching checkout after verifying the two deployed peers.
Keep the ordinary ownership scan. These commands add transfer permissions
to the review and cannot clear them. Point `--config` at the same pinned
configuration with **both** peers. Record the earlier NFT creation block
from independent creation receipts, including any period before either
address first held a token. Scanning from the first transfer can miss
operator approvals.

| Command | Inputs and coverage | Review |
| --- | --- | --- |
| `approval-history` | `--first-block` in decimal through the configured confirmed block, both inclusive. | Replays ordered `ApprovalForAll` logs for both addresses, including revocations. |
| `approvals` | `--history` plus `--first` ordinal starting at 1, `--limit` 1–15 and `--part` starting at 1. | Confirm each token approval separately. Check each observed current-owner/operator pair on both collections, 25 pairs per part. Fetch all `parts` for the same ordinal range. |
| `approval-summary` | `--history` and all saved approval page paths. No RPC needed. | Match history digest, snapshot, attempt, import progress, operator parts, owners and IDs. Review `per_token`, `collection_wide`, `inventory.missing_ordinals` and `inventory.unresolved_contract_holders`. |

**Long histories.** Each discovery reads ranges of at most 2,000 blocks
under the same 60-second, 256-call and 1,024-POST budget per invocation.
Use `--last-block` for segments of at most 500,000 blocks. Split earlier
on a timeout or provider limit. For example, with first creation at
100 and a review anchor at 500123, run from the checkout. Replace the
example heights and use absolute private input and output paths outside Git.

~~~sh
python -I -B scripts/inventory-nft-holders.py approval-history --config peers.json --first-block 100 --last-block 499999 --output part-a.json
python -I -B scripts/inventory-nft-holders.py approval-history --config peers.json --first-block 500000 --last-block 500123 --output part-b.json
python -I -B scripts/inventory-nft-holders.py approval-join --config peers.json --first-block 100 part-a.json part-b.json --output all-logs.json
~~~

Supply segments in ascending order, including empty ranges. The join
requires the original start, contiguous inclusive ranges and the same
final anchor. A segment cannot serve as full history. Use `all-logs.json`
as `--history`. Keep each file within 2 MiB. The join and approval summary
each admit at most 1,000 part files totaling 16 MiB. The combined history
must fit both 3,000 logs and the file limit. If these limits prevent full
coverage, stop and obtain independent archival review. Never truncate the
history, skip accounts or increase limits to obtain a clean result.

**Interpreting the review.** The destination imports its supply header
before individual IDs. Domain 0 cursor 0 or 1 has imported no IDs. Cursor
2 has imported ordinal 1. The scanner compares the forward and reverse
mappings and owner for each imported ID. `null` means not yet imported.
The zero address means no token-specific approval. Neither excludes a
global approval, which can predate the mint. A repeated owner gets one
global entry per operator and separate findings for each approved ID.
The review covers current holders, not future buyers.

Use `--aborting` on approval pages and summary together only while the
source is frozen and aborting (state 1, phase 6) and the target cancelled
(state 4, phase 7) for this same attempt. Standard ownership pages still
reject a cancelled target. Before `commit()` require a complete import
and an independent check of funding and all handoff gates. Before
`finishAbort()` resolve source permissions even if import was partial.

Exit 1 means a failed operation, including missing operator parts. Exit 2
from the approval summary means missing ordinals, flagged owners or grants.
Exit 0 never establishes completeness of RPC logs, current key control or
release approval. Verify creation heights and logs independently. Repeat
all reads at a new common anchor after a change, reorg or delay. Signed
listings, wallet modules and escrow deposit records need separate review.

## Input validation and failed commands

Each config or page must fit within 2 MiB. The reader stops at one byte
beyond that limit and rejects an oversize input before parsing.
Duplicate object fields and nonfinite/overflowing numbers reject, and parser-limit
failures use the same sanitized failure path. Do not hand-edit evidence to make
it pass: reduce a genuine oversized page through a smaller scan and rerun at the
same pinned block, or repair the reviewed config and collect a new observation.
Checksums detect corruption, not forged data.

Invalid arguments return exit 1 with a fixed message that omits supplied
values. Use `--help` for the supported flags. Credentials must use the external
RPC environment setting, never command-line arguments, reports or Git. Failure
preserves existing output and cannot approve a migration. [Scoped tests](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/system-adversarial-20261026/ops-input/VERIFICATION.md).

## Resolve each flagged owner

All contracts and code-bearing delegated accounts are unresolved by default.
There is no automatic exemption for a multisig, an ERC721Receiver implementation
or a marketplace name. Review each owner and exact old/new collection pair:

| Review | Required evidence / action |
| --- | --- |
| Ownership and authority | Identify the authorized escrow beneficiary or wallet operators and the current withdrawal/release permissions. No-code addresses still require ordinary custody/key review; absence of code does not prove access to keys. |
| Implementation and mutability | Inspect proxy implementation, beacon/admin, delegation targets and upgrade authority. Runtime hash alone does not bind these. Record addresses, storage/code observations, reviewer and block. |
| Exact replacement behavior | Rehearse receipt, NFT transfer/release and LP/royalty claims against the exact replacement address/code. Test collection allowlists, hardcoded addresses, callback expectations and any marketplace or custody adapters. ERC165/receiver support alone is insufficient. |
| Incompatible or unresolved escrow | Have its authorized user withdraw to an address they control **before freeze**, using the escrow's existing supported procedure. Cancel preparation if its workflow needs ordinary economic operations. Do not substitute an administrator-selected owner. |
| Listings and approvals | Cancel obsolete listings as needed, notify marketplaces, prepare new collection recognition and update indexing. ERC721 approvals are not imported; never grant replacement approvals automatically. |

Store rehearsal receipts/simulations and reviewer decisions in the release evidence,
linked to the owner, held token IDs and exact successor. The tool deliberately
does not accept an unchecked “compatible” flag that converts this into approval.
Page checksums detect accidental edits, not forged provider or local evidence.
Use independently trusted RPC/code review for high-value migrations.

## Interpreting the isolated holder checks

The [V12 holder and payment rehearsal](../TODO.md#replacement-safety-and-recovery)
included a single-authorizer wallet, a two-caller threshold model and a
receiver accepting either collection. Each claimed an original-currency
royalty and released the NFT after commit and again on the independent
abort branch. The transfer preserved LP shares, pending LP ETH and royalty
weight. The threshold model refused a missing second authorization and
reused approvals. This does not certify any specific multisig or proxy.

An escrow restricted to the original collection allowed a withdrawal
before freeze. In a separate VM snapshot it could hold the successor NFT
but could not release it. That snapshot was discarded. This is a reason
to block commitment until the actual owner can withdraw or demonstrate
compatibility. Never send a production NFT to an escrow as a test.

### Escrow deposit records and approvals

The [RC1 rehearsal](../evidence/popl-offline-20261231/VAULT_RC_INTERRUPTION.json)
showed two different risks. The same owner appeared on both contracts,
but the escrow had no beneficiary record under the new address. Import
did not call its receiver. A global approval granted directly on the
destination before import was still present afterwards. No approval
was copied from the source.

[Check token and operator permissions](OPERATOR_MANUAL.md#check-approvals-before-commit-or-abort-completion)
on both addresses. Repeat before either irreversible commitment or
completion of an abort. A frozen transfer does not prevent an approval
change. The scan does not enumerate these permissions. Preserve a new
block-specific record with the owner, collection, ID, approved address,
operator checks and demonstrated beneficiary release.

Before commitment, [compare all three inventories](OPERATOR_MANUAL.md#compare-owners-and-permissions-before-commit-or-recovery)
using independently pinned whole approval histories from the earlier creation
block. A clean permission summary alone can still describe a partial import
or disagree with the ordinary owner scan at the same block.

## Freeze, final review and recovery

1. Run the initial complete inventory while owners can still move their NFTs.
   Resolve every code-bearing owner or postpone the operation.
2. Follow the [fixed-artwork handoff procedure](CANONICAL_HANDOFF.md).
   Confirm the expired sale, one-hour window, royalty opening and parked LP.
   After ownership freezes, create a **fresh complete paired inventory at one
   confirmed frozen block**. Compare every ordinal, token ID, holder and code
   observation against the planning inventory. Check new owners, mints and
   changes to wallet control or escrow implementation before proceeding.
3. Recheck canonicality, freeze/abort state, exact successor commitments, mutable
   escrow implementations and all review evidence immediately before committing.
   Inventory completion does not verify balances/backing or approve retirement.
4. If any holder remains incompatible after freeze, **stop before commit**.
   Governance starts `abort()`. Reconcile and return only legs already funded,
   including any zero-value acknowledgments. Never complete funding just to
   abort. Once abort starts, switch to [the recovery procedure](OPERATOR_MANUAL.md#size-a-paused-v12-replacement)
   and stop **ordinary** scans of the cancelled importer. Keep the paired
   frozen inventory and collect both peers' `--aborting` approval pages.
   [Compare the holder evidence](OPERATOR_MANUAL.md#compare-owners-and-permissions-before-commit-or-recovery)
   for the same attempt. Governance calls `finishAbort()` only after full restoration. Source pause and parking may persist. Verify
   transfers are available before the authorized holder withdraws and the review
   restarts. A failing external asset can still block restoration.
5. After commit, the old source cannot be revived. Verify the new owner can claim
   and release the NFT, publish collection cutover notices, switch reviewed service
   bindings and verify late royalty forwarding. Keep both inventories and receipts.

The [V12 inventory checks](../tests_python/test_holder_preflight.py) use
synthetic RPC responses. Neither these checks nor the [historical verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/holder-preflight/VERIFICATION.md)
qualify any actual escrow or marketplace. No deployed PoPL inventory was
available for a live rehearsal in this change. Holder principal return, any later
token exchange and a new deployment are not qualified by this owner inventory.
