# Maintaining the project Todo

## Callable function reference maintenance

For V12 maintain the [complete call sheet](V12_CALLS.md) and its reviewed
examples and authority map. Recheck using the [capsule procedure](WORKLOAD_COVERAGE.md#fixed-artwork-v12)
and update the [review profile](OPERATOR_MANUAL.md#prepare-and-check-an-offline-reviewhash)
if any arguments or permissions change. The earlier reference below remains
tied to its source.

When a public/external function, parameter, output, permission or behavior changes,
update [the source-bound function reference](CONTRACT_FUNCTIONS.md) and its concise
behavior/authority notes with the same change. Regenerate from the current normal
compiler ABI and check source bindings; do not hand-edit signatures or infer
permissions from visibility alone. Also review [operator-call-examples.json](operator-call-examples.json),
then regenerate the short tables with `python scripts/generate-operator-reference.py`.
`--check` verifies complete ABI/tuple/value coverage and the five-word explanation
limit; it does not simulate or authorize calls. The normal verifier checks both
references. Preserve exact procedures and failure/recovery boundaries.

**[TODO.md](../TODO.md) is the only task-status checklist.** It is ordered with Smart contracts first, Backend second and Frontend third, followed by Creator tasks / ZZZ team, testing, security/audit, operations and future migration. Expand a task's acceptance criteria for its detailed release requirements. The website has no Todo page or generated task data.

| Document | Purpose | Update when |
| --- | --- | --- |
| [Project Todo](../TODO.md), generated from [the ledger](project-todo.json) | Tasks, status, remaining work and acceptance criteria | Work progresses or a requirement changes |
| [Capability catalog](IMPLEMENTATION_STATUS.md) | Implemented mechanisms and owning technical guides | Behavior changes |
| [Current review](../reports/CURRENT_REVIEW.md) | Sole cross-project assessment and verification limits | Source or evidence changes |
| [Findings](AUDIT_FINDINGS.md) | Sole current findings and accepted-limit register | A finding is reassessed or corrected |
| [Release approval record](RELEASE_CHECKLIST.md) | Exact candidate, configuration, reviewer decisions and final go/no-go | A release is submitted for review or approved/rejected |
| [Operator manual](OPERATOR_MANUAL.md) | Management actions, roles, parameters, incidents and recovery procedures | Any operator-facing functionality, command, permission, limit or behavior changes |
| [Engineering roadmap](ROADMAP.md) | Work sequence and dependencies, linked to the owning Todo tasks | Sequencing, prerequisites or pre-seal boundaries change |

The [security audit plan](SECURITY_AUDIT_PLAN.md) explains threat models and review criteria. It does not carry a separate task status. The capability catalog, current review, findings and approval record have separate roles; none is another Todo.
A user-declined task may retain its stable ID with status `excluded` (Not planned);
this is neither implemented work nor a launch blocker. Record the decision without
changing the underlying economic or security rules.

Questions requiring the token/pool creator belong in [Creator tasks / ZZZ team](../TODO.md#creator-tasks--zzz-team). Record the dated answer, responsible party and evidence there; keep implementation and independent qualification in the linked technical task. An answer does not close its technical release gate. Preserve stable IDs when moving a task between sections.

For every feature, fix, resolved issue, new task or decision:

1. Update [project-todo.json](project-todo.json): status, remaining work, optional `acceptance` criteria and review date. Use stable unique task IDs; each generates a `TODO.md#task-<id>` link. Give every task an `href` to its most relevant published repository file or section, relative to the repository root; its title stays clickable. Keep links current when files move. Record task status only here. Update the feature reference only when behavior/evidence changes, and the approval record only when release scope or a review decision changes. Do not copy unchecked task lists into either reference.
2. Review operator impact. Update [the operator manual](OPERATOR_MANUAL.md) and linked specialist runbooks in the same change for new/changed functions, permissions, defaults, configuration, lifecycle, service behavior and failure modes. Include the exact call/config, authority, prerequisites, effects, verification, stop/restart, rollback and irreversible boundaries. If no procedure changes, explicitly record that conclusion in the change summary. Check source/ABI names and document links; reuse unchanged test evidence. The manual describes procedures, never a second task-status list.
3. Run `python scripts/sync-project-todo.py`, then the same command with `--check`. Generated `TODO.md` must match the ledger. Reconcile roadmap prerequisites and task links when the work sequence changes; it must not maintain a second status list. A local implementation, provider choice, production rehearsal and audit are different milestones.
4. Commit and push the intended checklist changes to ABEF/AAA. Do not include unrelated working changes just to publish a task update. For Python source publication run `python scripts/check-python-publication.py --index` on the intended staged set, then check HEAD after committing; untracked local files cannot satisfy published imports. Verify the remote commit/file before reporting it published.
5. Update repository context when decisions change. Website product changes still follow local verification, website commit/push and server deployment; Todo-only changes do not modify or redeploy the website.
6. Report local and GitHub status separately. If publishing is blocked, state the outstanding step. Do not promise synchronization based on local saves.

This is a required development procedure, not a background synchronization service. Future sessions must read the repository instructions. No global personal memory is assumed.

## Keep current guides concise

Use [the documentation map](README.md). Replace obsolete guidance within its owning
guide instead of adding another dated checkpoint above it. Current context belongs
in AGENTS and the single current review; exact historic changes belong in Git.
Preserve required machine evidence, failure provenance and source identities. Historical interfaces never override the selected current profile.

Merge duplicate pages only after retaining distinct procedures and repairing
incoming links. If immutable evidence links an old design, keep a short explicit
historical pointer to its exact Git text. Before consolidating dirty Markdown,
save and hash original drafts outside Git; do not stage unrelated code changes.
Validate current links/anchors, generated Todo/reference and unchanged code pins;
do not rerun contract suites for documentation-only edits.

## Historical obligation reconciliation

Use the [whole-history map](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/full-history-reconciliation-20261104/REVIEW.md)
and original pointers when revisiting an old finding. Keep correction, changed
architecture, accepted risk, open implementation and actual qualification
separate. Removed creator/bridge tasks must not be revived without a new decision;
their receipt-backing/recovery principles still apply. A topic-level match is not
proof that every subfinding was fixed. Preserve unanswered evidence/decisions
under their existing stable task IDs and original report scope.

For Solidity/toolchain changes, check the actual static CI default as well as new
analysis/report links. Update its full strict source-bound record with the same
change; preserve old artifacts. The current-default regression should fail on
unreviewed drift rather than silently accepting an old report.

A completed historical reconciliation means each requested original ID has an
individual source/decision assessment with its original pointer/hash retained;
it does not mean every obligation is resolved. Split source implementation from
live qualification, retired requirements, evidence-only records and accepted
risks. Give duplicates explicit pointers without dropping their distinct
subclaims. A source-labelled excerpt/hash must come from that exact Git revision,
not a simultaneously edited working file. Keep new-fix proof separate from the
baseline. Avoid copying full original records already preserved in a tracked
ledger; link their exact provenance instead. Do not rerun unchanged suites just
to produce a new aggregate count. New focused verification must identify changed
behavior, failed baseline, final correction, overlap and any skipped checks.

## One report and one findings register

Maintain reports/CURRENT_REVIEW.md and docs/AUDIT_FINDINGS.md in place. Do not add
dated narrative reports or duplicate current finding ledgers. Retired narratives
and taxonomies are preserved at the pre-consolidation Git revision; repair active
links to their canonical owner or exact archived revision. Keep required compiler,
analyzer, receipt, source and recovery evidence byte-exact. A historical artifact
manifest describes its original Git tree, not completeness of the reduced checkout.

Acceptance criteria describe current requirements, not a growing transcript of
past pass counts. Preserve stable IDs, unresolved subclaims and original provenance.
Use focused checks for changed behavior; do not rerun unchanged suites for cleanup.
