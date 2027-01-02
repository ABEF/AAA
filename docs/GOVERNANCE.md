# Immediate governance

## Operator and authority boundary

There is one human project operator: the user. That operator controls governance
and runs the services. There is no separate operator role, committee or additional
human approval. Keep the automated keeper's limited service key separate from the
governance key; this does not imply another person. Production authorities remain
unset. The current candidate uses accounting 7, custody 5, portfolio 2, mint 3 and canonical V12. Production is **NOT APPROVED**.

The selected governance wallet calls target modules directly. Access authenticates
it through `canConfigure(caller)`; Access does not schedule or forward calls.
Governance configures supported sources, pools, routes, feeds, roles, ranges and
ordinary loss caps within bounds. It can pause/unpause, move same-pair LP, park it,
start irreversible collective holder return, or approve compatible pre-exit
same-chain replacement. Sealing fixes implementations and the ZZZ identity; it
does not remove configuration or reviewed-successor trust.

There is no operator-selected custody recipient. Collective exit returns actual
ETH+ZZZ by NFT shares to current owners. Custody5 also makes allocation/delivery
governance-only; governance still cannot select another beneficiary. Failed recipients stay backed for retry
or an owner-only fallback. No external custody exit, all-ZZZ consolidation,
issuer-exchange executor or bridge remains.

A separate globally paused, governance-only `Migration.emergencyRebalance`
manifest can explicitly bypass selected economic/timing checks. Disabling
financial guards can lose nearly all principal. Structural custody, settlement,
shares/rewards and lifecycle constraints remain. This is manual emergency work,
never an automatic keeper fallback. [Exact risk and controls](EMERGENCY_REBALANCE.md).

Guardian can pause, but cannot unpause, configure or move principal. Ordinary
pause preserves claims and transfers; canonical freezes and terminal locks have
separate effects. Keeper executes authorized bounded maintenance and pays gas.
Governance alone does not imply a keeper grant for ordinary `Vault.rebalance`.
Bootstrap disappears at seal. The current accepted mint recipient gains no management
authority from receiving payments. Historical unbound direct mint forwards the governed price (default0.05ETH).
The selected mint 3 checkout requires the SeaDrop helper, disables direct paid mint and keeps the
governed buyer price gross (default0.05ETH), with recipient proceeds net of actual
platform fees and network gas separate. The [source integration](OPENSEA_MINT.md)
is implemented; actual correct-chain onboarding/fees/payers and operation remain
unqualified.
The immutable artwork order assigns each slot at mint. This release has no VRF operator.

Read the [address inventory](DEPLOYMENT_ADDRESSES.md),
[holder-return procedure](HOLDER_COLLECTIVE_EXIT.md) and
[operator manual](OPERATOR_MANUAL.md). Documentation performs no live operation.

The user selected no governance timelock on2026-10-18. Old two-day templates,
zero-delay scheduled controllers and proposed route-manager roles are historical.

## Authorization without a waiting period

`ZZZAccessController.GOVERNANCE_VERSION()==2`. Its constructor takes nonzero
`initialGovernance`, `initialKeeper` and `initialGuardian`. No Timelock inheritance,
proposer/executor/canceller roles, operation queue or generic executor remains.
Use the governance wallet's own exact target/value/calldata, signatures and nonce.
A Safe owner calling from a personal wallet does not inherit the Safe's authority.
A wallet proposal alone is neither submission nor successful execution.

Before sealing, bootstrap configures the system. After sealing, the current
governance wallet configures supported modules while their lifecycle guards allow
it. Bootstrap is erased and module bindings cannot be replaced. Guardian/keeper
capabilities remain separately granted and revocable within their actual controls.

### Rotate the governance wallet

1. Inspect `governance()`, `pendingGovernance()`, lifecycle and the proposed
   wallet's exact chain/address, signers, threshold and recovery controls.
2. Current governance calls `Access.proposeGovernance(candidate)`. There is no
   delay. Zero cancels; the controller/current governance cannot be proposed.
3. The candidate itself calls `Access.acceptGovernance()`. Verify the event,
   new governance and cleared pending proposal. Proposal alone preserves the old
   wallet's authority. Preparation/frozen/terminal handoff states block rotation.

A pending mint-payment nominee can still accept after a governance transfer.
A pause cannot prevent acceptance. After cancelling, check the accepted
recipient, pending field and revision together. A successful cancellation
can follow a previously accepted nomination. Confirm inner-call success
and the actual wallet nonce before collecting new approvals.
Review current grants, including
those held by the outgoing wallet, and explicitly remove obsolete ones.
Follow the [handover checks](OPERATOR_MANUAL.md#transfer-authority-without-leaving-old-grants).
Lost
governance keys have no controller-admin rescue. One-person governance remains
supported; no new wallet or mandatory multi-person approval is imposed.

| Action | Permission and boundary |
| --- | --- |
| Select an enabled contribution route | The owner transaction selects it; exact policy/asset/caller guards remain. |
| Enable fixed ETH/ZZZ sources, routes or supported pools | Direct governance; no third contribution token or ZZZ replacement. Re-enabling validates actual dependencies. |
| Change feeds, converter wrapper policies, roles or strategy settings | Direct governance within each module's bounds and lifecycle. No delay proves a dependency safe. |
| Global pause/unpause | Guardian or governance pauses; only governance unpauses. Terminal exit is irreversible. |
| Stop a pool or minting only | `disablePool` clears selected capabilities without failing dependency reads; `setMintPaused` stops new mint requests. Full pool validation is needed to reopen. |
| Move/park/resume LP | Governance uses guarded `moveFunds`, exact paused `park`, or fresh guarded `resume`; same native ETH/fixedZZZ pair only. |
| Start/close collective exit | Paused governance calls `beginCollectiveExit(reviewHash)` then `closeBucket` for each captured bucket with reviewed raw minima. No chosen recipient. |
| Allocate/deliver principal | After all buckets close, governance alone submits/pays bounded `allocatePrincipal`/`distributePrincipal` batches; actual current owners receive funds. Holder earned-reward claims remain owner-controlled. |
| Manual emergency rebalance | Globally paused governance alone uses the reviewed retained-check manifest; optional financial bypass accepts near-total-loss risk. |
| Preparation/parking/canonical handoff | Governance controls the exact lifecycle; complete records/backing and atomic same-chain retirement/activation or funded abort remain required. |
| Replace sealed code | No generic in-place upgrade. Only implemented compatible pre-exit canonical handoff permits reviewed replacement code. |

### Resolve queued wallet actions

Governance and mint-recipient acceptance each check the pending address
at execution. Neither takes an expected nomination revision. A zero
proposal can clear a different nominee after a later change. Earlier
acceptance instructions can also succeed after canceling and nominating
the same account again. The mint proposal's review hash records the
review and does not lock the pending field.

Check all affected wallet queues and saved authorizations before reuse.
Resolve pending nonces, confirm the final recipient and verify every
independent grant. Use [the sealed authority review](OPERATOR_MANUAL.md#compare-governance-and-role-history)
to compare both confirmed endpoints and the intervening event sequence.
That review cannot cancel queued calls or enumerate historic grants
outside its interval. The separate preparation notice cancellation
requires its matching notice hash.

Use the [private inventory procedure](OPERATOR_MANUAL.md#check-outstanding-wallet-operations-offline)
with the exact comparison result. The inventory includes displaced nominees
and accounts whose grants have already ended. A saved call can matter again
if an address is nominated or authorized later. A competing operation at the
same nonce requires verifying which one executed, including the wallet's inner
result. Unsupported calls always require separate review.

When an operation disappears, [check the confirmed nonce outcomes](OPERATOR_MANUAL.md#explain-a-disappearing-wallet-operation)
between the two reviews. Keep both inventories, including retired wallets.
A competing call that consumed a nonce can have its own effects. Review
them before reusing a signer. A stored approval or a contract wallet's
internal authorization needs its own evidence.

[Check cancellation at each wallet nonce](OPERATOR_MANUAL.md#verify-wallet-cancellation-by-nonce)
before approving a replacement. A successful cancellation can leave
later approvals usable. A failed inner call can also consume the wallet nonce.
Require final PoPL role and nominee reads in both cases.

### Check consecutive handovers

Keep both retirement lists and independently retain the receipt capture
digest. The [continuity check](OPERATOR_MANUAL.md#explain-a-disappearing-wallet-operation)
compares adjacent review periods. It flags a retiring wallet that returns
as keeper, guardian or nominee, including when it was omitted from the
later retirement list. A changed grant or repeated acceptance needs
review even when the final state matches the plan.

The [focused controls](../evidence/popl-offline-20261231/VAULT_RC_INTERLEAVED.json)
reproduced a reinstated keeper that the two individual reviews missed.
This is an offline warning. Only an authorized on-chain action can revoke
a grant. Verify the accepted wallet, all surviving grants and any older
approvals before resuming the service.

## What is not a governance timelock

Ordinary rebalance cooldowns, sampled confirmation, transaction expiry, oracle
freshness and sequencer/finality policy serve execution/accounting safety. Direct
governance does not remove them. Ordinary defaults remain contribution 3%,
conversion 1%, maintenance 3%, each governed up to 10%; stronger caller/venue floors
and captured policy remain binding. The explicitly separate emergency manifest
may bypass selected economic/timing groups, not structural custody/accounting or
terminal/canonical locks. Parking and collective closes use raw minima, without
inventing a USD-loss promise. [Loss controls](EXECUTION_LOSS_POLICY.md).

Same-pair movement/parking keep principal inside the protocol. Collective exit
returns old ETH/ZZZ to holders; any later token exchange/new-chain project is
separate and does not automatically relocate existing NFT/reward rights. Failed
tokens, venues, governance access or receivers can still prevent recovery.

## Accepted trust boundary and release evidence

There is no advance warning window. Compromised governance can approve harmful
feeds, routes, parameters or compatible replacement code. Approved code hashes
identify bytes, not honest behavior. The user accepted reviewed different
successor code; no identical-code restriction is added. Emergency financial
bypass expands this trust further. [Change boundaries](CHANGE_AND_RECOVERY.md).

For the selected accounting 7, canonical V12 release, review the
[schema 4 pre-seal evidence](OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions)
for all 39 instances and the complete grant history. After sealing, reconcile
each change from a previously verified roster. Check wallet type, controllers,
threshold and recovery separately. The earlier accounting 6 / schema 10
inventory applies only to its original release.

The [zero-delay review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/immediate-governance/VERIFICATION.md) describes
its original scheduled controller, not this direct controller or later emergency
authority. Current sources, exact runtime/configuration observations, operating
rehearsals and independent audit/remediation remain required. See the
[sole governance task](../TODO.md#task-security-governance) and
[release approval record](RELEASE_CHECKLIST.md).
