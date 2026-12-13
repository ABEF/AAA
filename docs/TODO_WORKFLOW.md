# Maintaining the single PoPL Todo

[TODO.md](../TODO.md) is the authoritative task list, findings register,
qualification record, feature status and roadmap. Edit it directly.
The [historical sources](../TODO.md#historical-sources) contain original
criteria, evidence and prior versions. Never maintain a parallel status
file or copy the backlog into a website, prompt or runbook.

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

## Update a task

1. Read the [open findings](../TODO.md#open-findings), task row, package
   and exact prior evidence. Check the current source, build, configuration
   and dependencies. Keep a past failure visible when a later build passes.
2. Edit the existing row in `TODO.md`. Keep its `task-` anchor, section,
   guide link, status, package links and concrete acceptance check.
   Add a new stable ID only for new work. Follow this row format.

   ~~~markdown
   | <a id="task-example"></a>[Task name](docs/ARCHITECTURE.md) | In progress | [P01](#p01) | What is verified and what is needed next. |
   ~~~

   Use `To do`, `In progress`, `Implemented` or `Excluded`. Implementation
   is source-scoped. Mark operator-deferred tests explicitly. Put questions
   and verified answers from the ZZZ team under [Creator tasks](../TODO.md#creator-tasks--zzz-team).
   Preserve every applicable acceptance condition, including constraints in
   linked procedures. The baseline coverage proof protects the original IDs.
3. Revise the matching finding and package, decision, evidence link and
   review date only as applicable. Keep the 23 package IDs stable. Use
   relative paths from the repository root and immutable Git links for
   archived evidence. Do not include secrets or private configuration.
4. Update the [operator manual](OPERATOR_MANUAL.md) and specialist procedures
   when caller, input, unit, authority, behavior, guard, monitoring or
   recovery changes. Include freshness, stop/restart, rollback and
   irreversible consequences. Keep the [release record](RELEASE_CHECKLIST.md)
   for exact authorization decisions.
5. Run `python scripts/sync-project-todo.py` to refresh the count line,
   then `python scripts/sync-project-todo.py --check`. Check published
   links, requirements and the affected evidence. Preserve unrelated work.
6. Publish only reviewed changes on ABEF/AAA main. For Python changes run
   `python scripts/check-python-publication.py --index` and verify the
   committed revision. Check the remote head before reporting publication.
   Source publication grants no live authorization.


## Keep current guides concise

Use [the documentation map](README.md). Replace obsolete guidance within its owning
guide instead of adding another dated checkpoint above it. Current context belongs
in the single Todo; exact historic changes belong in Git.
Preserve required machine evidence, failure provenance and source identities. Historical interfaces never override the selected current profile.

Merge duplicate pages only after retaining distinct procedures and repairing
incoming links. If immutable evidence links an old design, keep a short explicit
historical pointer to its exact Git text. Before consolidating dirty Markdown,
save and hash original drafts outside Git; do not stage unrelated code changes.
Validate current links/anchors, Todo and generated references and unchanged code pins;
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
