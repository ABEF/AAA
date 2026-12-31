# Unsigned fresh pre-seal configuration planner

Use the [fixed-artwork example](../config/preseal-preparation.fixed-artwork.example.json)
for **guarded-fixed-artwork-20261214**, `schema17/mint3/V12/execution1/LP3`.
Assemble [the exact V12 source capsule](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
Pass `--source-capsule` for the PoPL release. The optional
`--build-profile` may only confirm its exact identity. Older randomness
instructions apply to archived profiles.

After any separately approved construction, compare the original deployment
and configuration records with the [V12 pre-seal checks](OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions).
Preserve the complete permission history starting at Access creation. The
planner cannot observe a chain or admit the separate [LP fee correction](ECONOMICS.md#fees-during-an-lp-increase)
under the frozen V12 identity.

```text
python scripts/prepare-preseal.py --build-profile guarded-fixed-artwork-20261214 --source-capsule /review/NEW-PoPL --input /review/fixed-artwork-preseal.json --output /review/NEW-fixed-artwork-review.json
```

The planner orders twelve conditional configuration families using the
selected build and ABI. Historical metadata2, F6 and bitmap V10 evidence
retains its own scope.
It performs **no RPC, simulation, signing, deployment, nonce reservation,
configuration adoption or sealing**. Existing contracts and environments stay.

This follows the [constructor reviewer](DEPLOYMENT_PREPARATION.md) and optional
[address/nonce planner](DEPLOYMENT_SEQUENCE.md). Those tools cover construction
and bindings; the new tool covers the subsequent twelve configuration families.
All are preparation, not authorization to submit transactions.

For V12, keep `release_unused_team_to_public=false`. A confirmed mismatch
requires correction of the reviewed sale terms and regeneration of the proof
manifest. Check all top-level addresses and discovered children before planning.
The planner rejects child collisions with assigned keepers and guardians,
a nonzero sequencer colliding with bootstrap or a child, and known contract
targets used for creator or positive fee payments. Unknown addresses stay
unresolved. A plan cannot verify the intended wallet or a payment callback.
Use [confirmed readback](OPERATOR_MANUAL.md#extend-the-sale-check-to-policy2-and-lp-bindings)
after separately authorized setup.

## Prepare a separate RC1 review

For `guarded-fixed-artwork-vault-rc1` use the verified RC1 directory as
`$rc` and the matching input. Keep earlier plans under their original pins.
Choose a new private file for `$setupReview`.

~~~powershell
python -I -B "$rc/scripts/prepare-preseal.py" --source-capsule $rc --input $setupInput --output $setupReview
~~~

Follow the [RC1 comparison procedure](OPERATOR_MANUAL.md#compare-rc1-setup-before-any-write).
The [offline checker](../rehearsal/popl-offline/rc_preseal.py) compares
the exact plan, original sale file and independent schema 3 binding input
for a fresh direct bootstrap. Resolve mismatches before using the plan.
Actual creation, configuration, authority history and dependency checks
remain separate. The published example above retains its original identity.

Before any irreversible artwork write, run the [RC1 delivery comparison](OPERATOR_MANUAL.md#match-rc1-artwork-to-the-setup-plan).
A synthetic directory can pass the setup structure check. Verify the
exact original CID, local content and metadata evidence separately.

## Capture the confirmed RC1 setup prefix

Use the [recovery procedure](OPERATOR_MANUAL.md#check-rc1-setup-after-an-interruption)
and [offline checker](../rehearsal/popl-offline/rc_setup.py) only for the
original, direct, unsealed bootstrap sequence on chain 4663. A complete
plan does not set either pause. After the last binding the comparison
expects a global pause, a mint pause, all planned calls in family order,
then the optional royalty gas edit if requested. No other nonce use is
supported by this check. Use original inputs and the final binding receipt
from the independently reconciled 44 construction records.

Save a new private UTF-8 JSON object, at most 16 MiB, with exactly
`schema` (integer `1`), `review_sha256` (lowercase SHA-256 of the entire
original setup review file, without `0x`), `anchor` and `records`.
Use genuine RPC values. Preserve each original provider response separately.
Use RPC hex quantities, e.g. `"0x0"`, for numbers below and JSON booleans
for flags. Keep the approved plan's file hash distinct from its internal
`manifest_sha256`.

| Field in `anchor` | Independent source |
| --- | --- |
| `chain_id`, `number`, `hash`, `timestamp` | `eth_chainId` and one confirmed canonical block before TEAM. Recheck the block after capture. |
| `bootstrap`, `sender_code` | `Access.bootstrap()` and `eth_getCode` of that address at the anchor. Direct EOA requires `"0x"`. |
| `confirmed_nonce`, `pending_nonce` | `eth_getTransactionCount` for that sender at the anchor and at `pending`. Check the wallet and another provider for unresolved work even if they agree. |
| `can_configure`, `sealed`, `minted` | `Access.canConfigure(bootstrap)`, `Access.isSealed()`, `NFT.mintedCount()`. Require true, false and zero. |
| `protocol_paused`, `mint_paused` | `Access.paused()` and `NFT.mintPaused()` at the same block. Require the precise pair for the supplied history. |

`records` is an ordered array. Start with the last binding
`NFT.setSeaDropMint(helper)`, then include every confirmed setup transaction
through the anchor. Each record contains exactly these four keys.

| Key | Required source |
| --- | --- |
| `transaction` | Full `eth_getTransactionByHash` result including type, chain, sender, target, nonce, value, input, hash and mined block coordinates. |
| `receipt` | Corresponding `eth_getTransactionReceipt` result including status, type, parties, null creation address, block coordinates and original logs. Never remove an unexpected event. |
| `block` | `eth_getBlockByNumber(height,false)` including number, timestamp, hash and ordered transaction hashes. Retain the same block contents for every transaction in it. |
| `sender_code` | `eth_getCode` of the bootstrap sender at that block. |

The checker compares exact planned inputs, mined order, hashes, receipt
status, selected event fields and observed pause flags. It checks the
SeaDrop events against each update and replays the sale history on a
complete match. It cannot authenticate a provider, establish finality or
prove every state change. Keep the [full schema 4 review](OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions),
creation trace checks, independent receipt review and live dependency
checks. If a capture cannot fit or the caller sequence differs, preserve
the originals and reconcile separately. Never trim data or retry a send
to obtain a match.

## Inputs and command

Copy the V12 example above into a new private review file. Keep unknown
values null. JSON booleans must be `true`/`false`; ABI integers are canonical
decimal strings, without signs/leading zeros except signed values where allowed.
Code/review hashes use nonzero `0x` plus 64 hex characters. File SHA-256 values
use 64 hex characters without `0x`. Do not enter a key, RPC URL or keystore.

The input is bounded to 64KiB; output to 16MiB, and each encoded call to64KiB.
These limits apply together. The output must be a NEW file in
an existing owner-controlled directory. Existing files, dangling entries and
collisions are preserved. The CLI rejects abbreviated/execution-related options
and sanitizes errors. A late publication error can leave complete unapproved
output: inspect and preserve it before using another fresh path.

| Field | Required meaning |
| --- | --- |
| `schema`, `profile`, `chain_id` | Exact example values: schema1, current source profile, chain4663. A historical build is rejected; no profile/source fallback. |
| `constructor_input` | Unchanged constructor-input schema: selected authorities/dependencies, assigned25top-level addresses, content and external review references. The existing constructor/build/source/ABI/normal-size checks run unchanged. Review digests are not independently verified by either tool. |
| `bootstrap` | Explicit public address of the actual Access constructor sender. Before seal, this is the configuration caller; governance is not automatically a substitute. Actual caller/control/code/canConfigure remain unverified. |
| `child_addresses` | Exact12constructor-helper roles from the example. Supply actual getter-derived addresses when known. Only a helper required as a call target blocks its own family/dependants; unused unknown children still require live graph verification. Never infer factory nonces or use zero as an unknown. |
| `settings` | The twelve fixed families below. Each family/object/field may remain null. Unknown own inputs or required preceding families block calldata. Unknown/extra fields reject. |

The tool accepts only this fresh, unsealed, zero-mint configuration phase. It is
not a partial-deployment/configuration resume tool. Inputs are unverified
assignments; they neither observe state nor prove any address is usable.

## Settings families and actual calls

The example expands nullable object fields. For list entries, use the field
names below or the source's `source_template()`, `pool_template()` and
`route_template()` helpers. Empty lists are deliberate choices, not unknowns.

| Family | Explicit inputs | Prepared calls / ordering |
| --- | --- | --- |
| `dual_usd` | `eth` and `zzz`: each `primary`, `secondary`, `maxDeviationBps`, `reviewHash`. Each source: `source`, `expectedCodeHash`, `independenceId`, `maxAge`, `feedDecimals`. | Two `Oracle.setDualFeed` calls. Distinct source addresses/IDs are required; IDs do not prove real independence. Source ages/decimals/agreement bounds are retained. |
| `fixed_zzz` | `expectedCodeHash`, `reviewHash` | `ActivationAssets.configureZZZ`, after feeds. Fixed ZZZ and declared hash must agree with the current Registry's immutable native profile. |
| `lp_asset` | `add_fixed_zzz:true` | `Rewards.addAsset(fixedZZZ)`. ETH is the existing native book; no third LP currency is added. |
| `migration_zzz` | `codeHash`, `reviewHash` | `Migration.configureZZZ`, matching Assets, Rewards and constructor-fixed Buyback ZZZ. No custody recipient/bridge is introduced. |
| `execution_sources` | `sources`: at most2 entries with `source`, `expectedCodeHash`, `reviewHash` | `Oracle.setExecutionSource(...,true,...)`. Each must match an admitted ZZZ primary/secondary and its pin. Enabled composite source precision must be18; its live interface/market remains unverified. |
| `native_pools` | At most 4 entries with `config` plus `orientation:"1"` | `PoolRegistry.configureNative`, then `Strategy.setRangeOrientation(poolId,1)`. V12 accepts at most one contribution destination. Production selection remains open. Never copy the test pool into a launch plan by default. |
| `routes` | `execution_pool_ids`, `execution_review_hash`, `conversion_routes`, `conversion_enabled` | Configure at most4 reviewed Balancer venues; add at most4 typed native-v4 fixed-ZZZ→ETH conversion routes; explicitly set converter enabled/disabled. Execution IDs must refer to admitted operations-enabled pools. No arbitrary router calldata or WETH/v3 path. |
| `confirmation` | `secondsRequired`, `maximumGap`, `reviewed`, `requireReferenceExit:true`, `referenceReview` | Configure confirmation and preserve independent same-side corroboration. A zero maximum gap means **stopped**, not a removed guard. No adaptive policy is enabled. |
| `artwork` | `order_hash`, `content_uri` and `constructor_input.qualification_evidence.metadata` | Check the fixed order and [directory format](DEPLOYMENT_PREPARATION.md#inputs-and-outputs). An empty constructor URI prepares the one-time bootstrap `NFT.setBaseURI`. A populated constructor URI must match byte for byte and emits no artwork call. |
| `seadrop_terms` | `artifact_path`, externally reviewed `artifact_sha256` | Load/rebuild the existing source-bound [OpenSea proof artifact](OPENSEA_MINT.md#prepare-the-plan-and-proofs-offline), match NFT/SeaDrop/payee/current initial0.05ETH price, then `SeaDropMint.configure`. The private file path is not copied into output. |
| `seadrop_upstream` | `publicKeyURIs`, `allowListURI`, `dropURI`; explicit EMPTY `existingFeeRecipients`, `existingPayers`, `existingSigners`, `existingTokenGated` | Fixed **NFT-forwarded** public-drop, allowlist, URI, payout, allowed-fee-recipient and payer updates. NFT is the target; the exact SeaDrop implementation is the first argument. Nonempty prior lists are unsupported fresh-state input, not automatically cleared. |
| `mint_end` | `end`, exactly matching the proof artifact's `publicEnd` | `NFT.setMintEnd` after terms/upstream review. It must still be in the future at inclusion. Royalty opening remains1hour after the official final end. |

Use order hash `0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646`.
The metadata evidence SHA-256 binds a separate review of files and delivery.
A missing digest blocks artwork and dependent sale calls. A provided digest
does not authenticate those files automatically.

Pool `config` contains `key` plus `depositsEnabled`, `operationsEnabled`,
`rangeBps`, `triggerBps`, `maxSpotDeviationBps`, `maxSlippageBps`,
`minRebalanceInterval`, `minDepositUSD`, `maxPositionUSD`. The key contains
`currency0`, `currency1`, `fee`, `tickSpacing`, `hooks`. Only native ETH/fixed
ZZZ, zero hooks, valid static fees/tick spacing and existing bounds are admitted.

Each conversion route contains `source`, `output`, `key`, `poolManager`,
`stateView`, `sourceCodeHash`, `outputCodeHash`, `poolManagerCodeHash`,
`stateViewCodeHash`, `reviewHash`. Output is native ETH with its exact marker;
fixed token/core/state pins must not contradict the Registry. Converter route
markets remain separate from principal custody pools.

The array bounds are finite **planner review-work bounds**, not new on-chain
lifetime capacities. URI strings are bounded to4KiB; the source-bound proof
artifact retains its existing8MiB limit. All stronger on-chain/user financial
guards still apply when a separately authorized operation executes.

## Results, deliberate stops and hashes

| Exit | Meaning |
| --- | --- |
|0 | Every family has enough consistent offline inputs to encode its conditional calls. All readiness/authority/runtime/approval flags remain false. |
|2 | A blocked preview was created. Inspect top-level and per-family `missing_inputs`; blocked calls have null calldata. No zero/default substitution. |
|1 | Invalid/unavailable input or uncertain publication; preserve existing/possibly complete output and inspect the exact reason. |

Each call records the fixed target role/address, explicit bootstrap, signature,
ordered typed arguments, zero ETH value and calldata. No gas/nonce/signature or
transaction envelope is prepared. The manifest pins producer sources, accepted
build/constructor review and used ABI definitions. Reusing shared native pin
constants adopts no historical validator, codec or deployment profile.

`manifest_sha256` is the canonical output fingerprint excluding that field.
It is **not** a contract `reviewHash`, `custodyHash` or permission. Review hashes
remain explicit operator-supplied evidence fingerprints; the contract does not
verify their preimages, and this tool does not invent missing hashes. The
OpenSea helper receives its separately rebuilt proof-manifest review hash.

`explicit_operating_stops` lists known deliberate stops: no execution venues,
conversion disabled, maximum observation gap0, no contribution destination,
or a pool with `operationsEnabled=false`. The latter names its exact pool ID
and stops contributions, compound and ordinary rebalance there; it does not
claim harvesting or earned-reward claims are disabled by that flag alone.
A complete static review can deliberately describe a stopped system. It never
means activation, maintenance or minting is ready. No automatic bypass/fallback,
unpause, relaxed source band, raised loss cap or adoption follows a tool result.

Constructor defaults are recorded, not changed: contribution3%, conversion1%,
maintenance3%, additional loss1%,85%position trigger, hybridOFF and adaptive
keeper rangeOFF. Explicit caller-selected bounded configuration is shown in the
call arguments. The approved human-price orientation is a real separate write;
it cannot be inferred from `rangeBps`.

## Before any later authorized execution

Independently reconcile actual chain, creation receipts, code/immutables/getters,
bindings, actual bootstrap/canConfigure, unsealed zero-mint graph, canonical
state and absence of preparation/exit. Confirm fresh empty upstream SeaDrop
lists, actual sale price/payee/root/payers/windows, and that `setMintEnd` remains
future at inclusion. Offline source review proves none of these live facts.

Qualify source independence/publication/liveness and fresh observations, live
token/dependency controls, usable pool/route depth, reference/venue compatibility,
custom OpenSea checkout, fixed order, content, complete fees and
operating services. Simulate exact calls against actual state and review full
fees before separately authorizing execution. A real call may safely reject if
the state or market has changed; never compensate by bypassing safeguards.

Sealing and release sign-off remain separate. This tool emits no seal call.
Public signing stays disabled; existing Anvil, journals, sites/services and the
user-paused heartbeat remain unchanged. See the [source-scoped report](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/preseal-planner-20261116/REVIEW.md)
and [operator procedure](OPERATOR_MANUAL.md#prepare-unsigned-pre-seal-configuration).

The V12 `seal_boundary_review` covers 39 instances and 20 unverified check
rows. Compare `expected_reads` for artwork/renderer, Policy2, idle canonical
V12, SeaDrop helper1 and royalty settlement4/allocation2 with the actual
getter results. Verify reciprocal bindings, zero mints, the 3,600-second
window and the payload7 code identity separately. For
`artworkAtOrdinal(uint256)` supply ordinals 1 through 1,000. The
[scoped mint read](PRODUCTION_PREFLIGHT.md#v12-pre-sale-readback)
samples 1 and 1,000. Full production admission and content checks remain
open. See [irreversible setup](SEAL_READINESS.md).

## Launch royalty workload and gas reads

The [launch-workload review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/launch-workload-20261117/REVIEW.md) supplies separate finite gas evidence. The unsigned planner now includes unverified `royalty_workload` and `gas_policy` rows. Read the actual royalty `assetCapacity()`, `assetCount()` and `assets(index)` for every zero-based uint256 index strictly below the observed count. Capacity16 permits16 ERC20s plus ETH; it does not imply they are already admitted. Read `ProtocolPolicy.gasPolicy()`, `royaltySyncGas()`, `sourceCallGas()`, `payoutGas()` and `gasFingerprint()` from the matching deployment.

Measure healthy, pending, initial-allocation and full-budget fault states
for the actual list. A per-currency allowance cannot establish aggregate fit.
The reviewed candidates retain 32M with 20% padding for contributions, 24M
with 25% for maintenance and 12M with 20% for claims. Check actual provider,
block and fee limits again before increasing capacity or admitting currencies.

The [historical F6 workload](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-final-six-20261118/REVIEW.md) passed 13 cold 20M calls, worst 16,460,899 raw and 19,753,079 padded. Those inputs cannot qualify V12, another currency list or a target provider.

## Optional activation royalty-read allowance

V12 payload7/allocation2 retains the separate activation-only ERC20
`balanceOf` cap (default 50,000 gas) and full-sync allowance (default 1M).
Optional `royalty_balance_policy:{"balanceGas":"50000","reviewHash":"REVIEW_HASH"}`
prepares a separate unsigned `setRoyaltyBalanceGas(uint32,bytes32)` after the
twelve families. Supply a real nonzero bytes32 review hash. Missing values
block the call and omission requests no write. Verify the actual cap and
gas revision and requalify healthy and faulted workloads before adoption.
The 10,000–1,000,000 gas bounds alone cannot establish feasibility.
