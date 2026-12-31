# LP movement and holder exit

**External custody-address exits are removed from the fresh accounting7 release.**
There is no principal/royalty exitCustody, all-ZZZ exit, recover, completeLocal or
operator-selected handoff recipient. Their former procedures/evidence remain
historical in Git and their source-bound reports.

Use [Collective LP exit to NFT holders](HOLDER_COLLECTIVE_EXIT.md) for irreversible
governance shutdown, actual proportional ETH+ZZZ returns, bounded direct payouts
and current-owner fallback. NFTs remain transferable and keep future royalties;
previously earned rewards remain claimable.

Before exit, governance can move the same logical bucket to another
admitted native ETH/ZZZ pool using `Migration.moveFunds` for active LP
or `Migration.resume` for parked principal. Keep target deposits disabled
until the new custody, both aliases, final fees and shares reconcile.
[Move the bucket and switch deposits](OPERATOR_MANUAL.md#move-an-existing-bucket-to-a-different-pool).

[Whole-collection replacement](CANONICAL_HANDOFF.md) is a separate
pre-exit operation. The fixed-artwork build requires matching canonical V12
peers. Close both physical legs and verify zero active residuals before
parked export. RC1 requires fresh bound code and destination commitments.
