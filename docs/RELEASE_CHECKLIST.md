# PoPL release decision record

Record the [PoPL manifest](../release/popl.json) digest, assembled build,
exact website revision and matching service hashes together. Reject a mixed
selection. Keep previous receipts and journals on their original release.

**No deployment, sealing or public opening authorized.** Use this form
only to record the accountable decision and its exact evidence. The
[project Todo](../TODO.md#release-order) owns all open work, findings,
qualification packages and supporting results.


## Release identity

Attach the [two-index reconstruction](DEPLOYMENT_PREPARATION.md#reproduce-the-staged-release)
from clean copies of both proposed commits. A working directory or a synthetic
index exercise cannot establish publication.

For Vault RC1 also require the [candidate reconstruction](DEPLOYMENT_PREPARATION.md#verify-the-rc1-git-inputs)
from both actual commits, the full RC1 manifest digest, and independent
review of any tools outside the assembly. Compare published identities
before approval. Record the verified source pair separately from any
later documentation commit. Recheck both selected file sets if either
head moves. Keep the original V12 and RC1 compiler identities distinct.
The [published RC1 pair](DEPLOYMENT_PREPARATION.md#published-rc1-source-pair)
has reconstruction evidence only. Every approval below remains outstanding.

| Approval field | Recorded value |
| --- | --- |
| Exact release commit and source/artifact manifest | Not approved |
| Chain, actual configuration and dependency/runtime hashes | Not approved |
| Authority, provider, content and marketplace identities and bindings | Not approved |
| Normal compiler/dependency lock and exact constructor gas/arguments | [Offline construction planner](DEPLOYMENT_PREPARATION.md) available; controlled local unsealed construction evidence is separate from still-unapproved release addresses/constructor execution/complete gas and fees |
| Operating/website/metadata acceptance | Not qualified |
| Independent security decision and remediation | Not recorded |
| Release date, accountable owner and accepted residual risks | Not recorded |

## Required sign-off record

| Responsibility | Named reviewer / evidence / decision |
| --- | --- |
| Frozen source, economics and independent audit | Not recorded; no approval |
| Actual configuration, deployment identity and sealing | Not recorded; no approval |
| Target-chain integration, gas, operating recovery and monitoring | Not recorded; no approval |

One human operator/governance is intended; this does not invent a committee or
another operator role. The automated keeper remains separately restricted.
Review completion is separate from authorization to submit public transactions.

## Separate decisions

| Decision | Owner, date, exact release and evidence | Decision and residual risks |
| --- | --- | --- |
| Deploy closed and unsealed | Unrecorded | Not approved |
| Accept live readback and authorize sealing | Unrecorded | Not approved |
| Authorize public opening | Unrecorded | Not approved |

<a id="required-testing-layers"></a>
<a id="market-valuation-and-operating-integration"></a>

Review the [required testing layers](../TODO.md#testing--qualification),
[market inputs](../TODO.md#p03), [acceptance checks](../TODO.md#acceptance-packages)
and [operating risks](../TODO.md#operating-limits-and-accepted-risks)
before recording a decision. A later source or configuration change requires
a fresh scope check. Do not copy previous approvals to a new release.
