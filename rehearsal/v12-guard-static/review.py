"""Verify the frozen guarded V12 detector projection and source-bound review.

Default --check needs only the repository plus its pinned dependencies, no
compiler or analyzer. For a new, independently obtained scan, --compare DIR
compares every detector against the recorded review without retagging evidence.
"""
import argparse
from collections import Counter
import gzip
import io
import json
from pathlib import Path
import re
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE/'scan.py'))
ROOT, sha, pinned, need = (S[name] for name in ('ROOT', 'sha', 'pinned', 'need'))
DEST = ROOT/'evidence/v12-guard-static-20261214'
OLD = 'evidence/bitmap-static-20261203/static-review.json'
HISTORY = '2df3907c973c554e049e439802eff9f3f483694d3a5b653fa5eecc285a889580'
PAIR = {'src/ZZZLPPositionExecutor.sol', 'src/ZZZLiquidityManager.sol'}
# This exact sequence binds the numbered rationale groups to the original
# fingerprint identities. A subsequent scan never obtains review by ordinal.
REVIEWED = '60dab083c6b1db1e6313bb73c5a283fe7c01f84903a2af298569091d68736f27'
RAW = '06513a54d726f5e14e88ecd40f461e3db37967de273a9dcf3343064d4045e076'
CAPTURE = 'a07aa22ba568360ab790feda3ef96626476546ed5235e6e3a4b4c6d74297dc67'
AST = '930c9cbe92a9fd9742120cea8ee6900dd5c63ec04a8a47abe2431807b59957c2'
LOG = '802f513f80e2f486aac50beaf636f8061cabbea8fbe5e7bb3f73929c5b82498e'


def compact(value):
    return json.dumps(value, separators=(',', ':'), sort_keys=True, allow_nan=False).encode()


def decisions():
    assignments = {}
    risk, fp, info = 'accepted_risk', 'false_positive', 'informational'

    def assign(keys, disposition, rationale):
        for index in keys:
            need(index not in assignments, 'Overlapping review')
            assignments[index] = (disposition, rationale)

    assign([0, 4], risk, 'The swap recipient balance is the deliberate pre-unlock baseline. The payload hash must be consumed, minOut and the exact recipient delta must match, and priced swaps revalidate the execution context. Unexpected receipts can still revert.')
    assign([1, 3, 8, 9, 10, 11, 13], risk, 'Only the Vault enters balance under the Manager lock. The pre-pull balances isolate existing funds from this budget. Review the exact pull, context after nonzero pull, venue/input limits and final refunds together. Unsupported callback assets or balance changes may prevent settlement.')
    assign([2, 7], risk, 'Funding and abort measure exact receiver deltas around release/return under phase, peer and nonreentrancy checks. A broken token or unexpected delta can stall the entire transition. Backing cannot be inferred solely from a prefund.')
    assign([5, 6, 12, 135], risk, 'Mint/increase brackets Vault pull, approval, PositionManager settlement, reset and refunds. Existing IDs additionally require exact gross native and ZZZ debts before any refund. A netted fee or changed balance may deliberately revert. Final mark, pool, ticks, ownership and liquidity checks remain needed after callbacks.')
    assign([14, 16, 17, 130, 136, 137, 138], risk, 'Manager-only locked entry validates each position. TAKE_PAIR opens native receipt only to PoolManager, clears sender/count before forwarding and pays the measured token delta to Vault. Secondary links may remain visible during close. Settlement still relies on the bound manager, Vault and exact token behavior.')
    assign([15], risk, 'canonicalRestore requires the Handoff, frozen state, an outstanding released row and zero call value. It forwards before clearing that flag within the return flow. Requires the reviewed Handoff lock and exact returned asset, not a permissionless receiver.')
    assign([18, 148, 149], risk, 'Native forwarding uses a low-level value call and requires success and the expected sender balance decrease. Unexpected native credits or a reverting receiver can stop execution. Removing this test would weaken conservation.')
    assign([19], risk, 'mintSeaDrop is payable for interface compatibility but rejects nonzero msg.value. SeaDrop settles payments outside the callback. Forced unrelated ETH can remain inaccessible.')
    assign([20], risk, 'Import is nonreentrant and checks peer, handoff identity, phase, row cursor and count. Each bounded batch relies on the fixed source/target modules to validate rows. A failed module reverts progress.')
    assign([21, 22, 131], risk, 'Freeze, settle and activation coordinate multiple modules under phase and nonreentrancy checks. External calls precede final state writes by design. Deployment bindings, settlement order and available gas are trust/liveness requirements.')
    assign([23, 25, 28, 29], fp, 'Emergency request fields are read in the emergency branch. Prior liquidity applies only to existing IDs. Manual unpriced plans use zero quote, guarded consolidation uses zero replacement marks, and ordinary replacement reads all four marks.')
    assign([24, 27], fp, 'No residual is represented by zero auxiliary liquidity and info. Nonempty data is obtained from the hybrid plan or from the checked secondary ID.')
    assign([26], fp, 'All five lifecycle fields are assigned by the state tuple before encoding the metadata context.')
    assign([30, 47], fp, 'Native debt is supplied by deploymentAmounts. The token debt is fetched before every hybrid replacement or existing-ID increase. Only a fresh nonhybrid mint skips the separate token debt, and it cannot enter the existing-ID equality branch.')
    assign([31], fp, 'The zero mint commitment denotes no mint helper. A configured helper must pass identity/profile checks before its hash is bound.')
    assign([32], fp, 'The module allowlist starts false and an unmatched identifier is rejected before binding.')
    assign([33, 36, 41], info, 'Ticks extracts packed boundaries only. Portfolio amounts and fingerprints use separate position/pool checks for the main and any secondary. A tick read alone cannot establish custody.')
    assign([34], risk, 'Freeze consumes the destination chain, controller and deployment commitment. The remaining notice field is not itself an execution condition. Review the notice separately before governance authorization.')
    assign([35, 45], fp, 'The auxiliary quote supplies liquidity. Both rounded debts are then calculated from the same mark and checked against available funds and the one-sided constraint.')
    assign([37], info, 'beginMint validates the caller, quantity and sale stage. The NFT consumes firstOrdinal and the review fingerprint. Stage enforcement and recording remain in the mint helper.')
    assign([38, 46], info, 'Spot reads the price component. The active-main check also uses the stored tick for edge semantics. These reads do not replace venue fee or net execution validation.')
    assign([39, 42], info, 'The call serves as an existence or registry validation through revert. The value is not a new rights assignment or token transfer.')
    assign([40], info, 'An existing ID preserves its ticks, a manual replacement uses request bounds and a new ordinary range consumes both target ticks. Price/policy verification is separate.')
    assign([43, 44], risk, 'Recovery synchronizes the recipient ledger before and after transfer and rechecks the target and activation cohort. It does not treat the sync return as a payout receipt. Reconcile actual allocation separately.')
    assign([48, 52], info, 'The URI parameter is distinct from the accessor. The configured URI is assigned to metadataBase.')
    assign([49, 50, 51], info, 'The three similarly named gas parameters are bounds checked and packed in explicit policy order with a new revision.')
    assign([53, 54, 55], risk, 'Canonical import, header and state transitions rely on enclosing handoff events and readbacks. Do not reconstruct these internal effects from financial events alone.')
    assign([56, 57], info, 'nativeReceived is a transient operation counter in storage, gated by nativeSender. Settlement requires exact native deltas. It is not a standalone credit ledger.')
    assign([58], fp, 'Vault-only beginEmergency reads a budget and requires a decodable emergencyBucket result and validateEmergency before storing it. A zero-code address cannot pass the typed return.')
    mint = {59, 63, 77, 86, 113, 124}
    assign(sorted(mint | {142}), risk, 'The mint helper bounds the batch and remaining supply. Every item still executes external reads, storage writes and safe receiver callbacks. Measure worst-case gas. A rejecting recipient can revert the whole batch.')
    assign(sorted(set(range(59, 130))-mint), risk, 'Canonical loops touch modules, backing or peer data. Fixed domains and cursor limits on row I/O do not assure that whole-domain work fits. Verify maximum backing/alias dimensions and costly or unavailable dependencies separately.')
    assign([132, 133], risk, 'unlockCallback requires the configured PoolManager and exact pending hash, consumed before swap. Exact input, output floor, quoted-state advance when priced and settlement checks remain. Confirm external manager behavior and native callbacks at integration.')
    assign([134, 139], risk, 'Only the handoff enters capture/import. Portfolio and accounting validation cross contract boundaries during a multi-stage snapshot. Handoff isolation, bound modules and exact import order remain required.')
    assign([140], info, 'The Vault notification checks ownership, traits and shares. Royalty activation may emit events before MetadataUpdate. Read confirmed state rather than deducing earned units from this metadata event.')
    assign([141], risk, 'Mint checks the configured end against block timestamp, then checks the end again after safe receipt. Exact inclusion near a sale boundary is uncertain.')
    assign(range(143, 148), risk, 'These branches separate accounting, lifecycle or callback cases. Simplifying by dropping checks is unsafe. Validate ordinary and authorized emergency paths independently.')
    assign(range(150, 166), info, 'Structural interface overlap alone does not require adding inheritance. Check selectors, actual bindings and runtime behavior independently.')
    assign(range(166, 176), info, 'Version and capacity selectors intentionally follow the uppercase constant ABI.')
    assign([176], risk, 'The literal encodes a fixed public artwork order. External catalogue and ordinal checks remain required.')
    assign([177, 178, 179], info, 'The values encode integer gas bounds and defaults, independent of financial units and external gas acceptance.')
    assign([180], risk, 'Caching backingAssets length is an optional gas change. Preserve full backing review and qualify worst-case costs first.')
    need(set(assignments) == set(range(181)), 'Incomplete manual review')
    return assignments


def advisory_screen(doc):
    """Syntactic controls only. Solc may introduce calls not in the source AST."""
    settings = doc['input']['settings']
    need(settings['viaIR'] and settings['evmVersion']=='cancun'
         and settings['optimizer']==dict(enabled=True, runs=1, details={'yul':False}), 'settings drift')

    def visit(node):
        if isinstance(node, list):
            for item in node:
                yield from visit(item)
        elif isinstance(node, dict):
            if 'nodeType' in node:
                yield node
            for value in node.values():
                yield from visit(value)

    asts = [x['ast'] for x in doc['output']['sources'].values()]
    declarations = {n['id']:n for n in visit(asts) if n['nodeType'] in ('StructDefinition', 'FunctionDefinition')}
    structs, edges = {}, {}
    named, requires = [], 0
    for uid,node in declarations.items():
        if node['nodeType']=='StructDefinition':
            structs[uid] = {n['referencedDeclaration'] for n in visit(node['members'])
                            if n['nodeType']=='UserDefinedTypeName'}
        else:
            edges[uid] = set()
            for call in visit(node):
                if call['nodeType'] != 'FunctionCall':
                    continue
                target = call['expression']
                if 'referencedDeclaration' in target:
                    edges[uid].add(target['referencedDeclaration'])
                if target.get('name')=='require':
                    requires += 1
                    if any(n.get('names') for n in visit(call['arguments'][1:])):
                        named.append(call['src'])

    def cycles(graph):
        for start, targets in graph.items():
            queue, seen = list(targets), set()
            while queue:
                current = queue.pop()
                if current==start:
                    yield start
                    break
                if current not in seen:
                    seen.add(current)
                    queue.extend(graph.get(current, ()))

    return dict(settings={k:settings[k] for k in ('viaIR','optimizer','evmVersion')},
                units=len(asts), structs=len(structs), recursive_struct_ids=sorted(cycles(structs)),
                function_definitions=len(edges), direct_call_cycle_ids=sorted(cycles(edges)),
                require_sites=requires, named_require_errors=named)


def capture(directory, pins):
    summary = json.loads(pinned(directory/'RESULT.json', CAPTURE))
    need(summary['input_sha256']==pins['compiler_input_sha256'] and
         summary['output_sha256']==pins['compiler_output_sha256'] and
         summary['report_sha256']==RAW and summary['success'] is True, 'Wrong scope')
    log = pinned(directory/'slither.log', LOG, 8<<20)
    need(b'. analyzed (235 contracts with 102 detectors), 598 result(s) found' in log, 'Analyzer counts')
    ast = json.loads(pinned(directory/'build-info/89951eb7eda45bda.json', AST, 32<<20))
    for name,row in ast['input']['sources'].items():
        pinned(directory/name, sha(row['content'].encode()))
    report = json.loads(pinned(directory/'slither.json', RAW, 128<<20))
    need(report['success'] is True and not report['error'], 'Analyzer failed')
    projection = [{k:x[k] for k in ('check','confidence','impact','description')}
                  for x in report['results']['detectors']]
    need(len(projection)==598 and b'Users' not in compact(projection), 'Projection scope or host path')
    return dict(detectors=projection, analyzer=summary, compiler_screen=advisory_screen(ast))


def assess(packet, checker, source_dir, other=None):
    findings = packet['detectors']
    prior = json.loads(pinned(ROOT/OLD,HISTORY,2<<20))
    historical = {x['fingerprint']:x for x in prior['findings']}
    paths = [p.relative_to(source_dir).as_posix() for p in (source_dir/'src').rglob('*.sol')]
    paths.extend(['foundry.toml','package-lock.json','slither.config.json'])
    hashes = {p:checker['source_hash'](source_dir/p) for p in paths}
    changed = {p for p,v in hashes.items() if v!=prior['source_sha256_lf'].get(p)}
    fp, desc = checker['fingerprint'], checker['normalized_description']
    rows, selected, groups = [], [], decisions()
    lp = Counter()
    for x in findings:
        key = fp(x)
        references = set(re.findall(r'\b(src/[a-zA-Z/0-9_]+\.sol)\b',desc(x)))
        need(references and references <= hashes.keys(), 'Unbound reference')
        row = dict(x,description=desc(x),fingerprint=key,referenced_paths=sorted(references))
        if references & PAIR:
            lp[x['impact']] += 1
        if key not in historical or references & (changed | PAIR):
            ordinal = len(selected)
            selected.append(key)
            disposition, reason = groups[ordinal]
            row.update(disposition=disposition,rationale=reason,review_number=ordinal)
        else:
            old = historical[key]
            need(fp(old)==key and set(old['referenced_paths'])==references and old['rationale'].strip(),
                 'Historical identity drift')
            row.update(disposition=old['disposition'],prior_fingerprint=key,
                       rationale='Exact direct-source reuse only. See pinned bitmap review for the original context. '+old['rationale'])
        rows.append(row)
    need(sha(compact(selected))==REVIEWED, 'Unexpected changed finding identities or order')
    report = dict(success=True,error=None,results=dict(detectors=findings))
    review = dict(source_sha256_lf=hashes,findings=rows,independent_audit=False)
    check = checker['check']
    need(not check(report, review, source_dir), 'Strict review matcher refused')
    if other is not None:
        need(not check(other, review, source_dir), 'Independent scan differs from frozen review')
    for bad in (findings[1:], findings+[findings[0]], [dict(findings[0],impact='X')]+findings[1:]):
        need(check(dict(report,results=dict(detectors=bad)),review,source_dir), 'Detector control')
    need(check(report,dict(review,source_sha256_lf=dict(hashes,**{sorted(PAIR)[0]:'0'*64})),source_dir),
         'Source drift control')
    return review, dict(changed_against_bitmap=sorted(changed), total=len(rows), manager_executor=dict(lp),
        direct_contexts=len(selected), exact_reuse=len(rows)-len(selected),
        absent_from_bitmap=sum(x['fingerprint'] not in historical for x in rows),
        dispositions=dict(Counter(x['disposition'] for x in rows)),
        controls_rejected=['missing detector','duplicate detector','changed impact','changed executor digest'],
        strict_matcher_coverage=True, source_bound_review_sha256=sha(compact(review)))


def replay(packet, other):
    """Assemble from pinned source, never reinterpret the V10 checkout as V12."""
    rebuild = runpy.run_path(str(ROOT/S['REBUILD']))
    original, source_hashes, controls = rebuild['source']()
    release = S['release']()
    need(sha(original)==release['compiler_input_sha256'] and controls==release['controls_sha256']
         and len(source_hashes)==101, 'Compiler input identity')
    checker = runpy.run_path(str(ROOT/'scripts/check-slither-review.py'))
    with tempfile.TemporaryDirectory(prefix='cache-serial-guard-static-check-', dir=ROOT) as folder:
        src = Path(folder)
        for name,value in json.loads(original)['sources'].items():
            if name.startswith('src/'):
                (src/name).parent.mkdir(parents=True,exist_ok=True)
                (src/name).write_bytes(value['content'].encode())
        for name in ['foundry.toml','package-lock.json','slither.config.json']:
            (src/name).write_bytes((ROOT/name).read_bytes())
        return assess(packet, checker, src, other)


def describe(packet, raw, stats):
    return dict(date='2026-12-14',profile='guarded-fixed-artwork-review-20261213',
        release_sha256=S['INDEX'], analyzer=packet['analyzer'], parsed_contracts=235,
        detector_classes=102, dependency_findings_excluded=True,
        scan_sources_sha256_lf={p:sha((HERE/p).read_bytes().replace(b'\r\n',b'\n')) for p in ['review.py','scan.py']},
        baseline=OLD, baseline_sha256=HISTORY, projection_sha256=sha(raw),
        private_hashes=dict(build_info=AST,log=LOG,capture=CAPTURE,full_report=RAW),
        **stats, compiler_screen=packet['compiler_screen'],
        advisories={
            'sources':['https://raw.githubusercontent.com/ethereum/solidity/develop/docs/bugs_by_version.json',
                       'https://raw.githubusercontent.com/ethereum/solidity/develop/docs/bugs.json'],
            'scope':'0.8.26. Ten variant entries observed via official moving text. No raw registry digest or immutable snapshot.',
            'SOL-2026-10 / SOL-2026-7':'Published Yul optimizer condition absent. The new entry since the bitmap screen is SOL-2026-10.',
            'SOL-2026-9 / SOL-2026-5 / SOL-2026-8 legacy':'Legacy codegen condition absent with viaIR.',
            'SOL-2026-8 viaIR':'No recursive struct references detected in the source AST.',
            'SOL-2026-6':'No named custom-error arguments found in require calls in function definitions.',
            'SOL-2026-4 / SOL-2026-2':'No direct resolved source call cycles. Modifiers, indirect calls, generated helpers and optimizer spills are not proved by this.',
            'SOL-2025-1':'No array copy or clearing added by the gross-debt change. Retain the storage slot wrap assumption and final compiler review.'
        },
        replay='python -I -B rehearsal/v12-guard-static/review.py --check',
        regenerate='Run scan.py with --build <guarded-stream-dir> --tools <pinned-tools-root> --output <fresh-private-dir>. Compare with review.py --compare <fresh-private-dir>. Never replace original evidence.',
        read_full_review='Add --export <fresh-private-file> to --check to materialize the complete matcher review with prior context.',
        limits=['Analyzer exit is findings-present. Review coverage does not prove security or authorize release.',
                'Internal grouped dispositions. Exact reuse binds normalized detector content and its directly referenced files only. Transitive or runtime dependencies can still change.',
                'Accepted risks include unavailable dependencies, balance-delta refusals, authority and protocol trust, complex callbacks and maximum workload gas. No public or live integration exercised.',
                'No new compilation or test suites. The offline checker reconstructs matcher coverage, not raw AST generation or the advisory web lookup.',
                'Tool version and selected file pins do not attest the complete host, installed environment or all compiler behavior.'],
        independent_audit=False,production_approved=False)


def checked_scan(folder, pins):
    summary = json.loads((folder/'RESULT.json').read_bytes())
    need(summary['input_sha256']==pins['compiler_input_sha256'] and
         summary['output_sha256']==pins['compiler_output_sha256'] and
         summary['release_sha256']==S['INDEX'] and summary['controls']==S['CONTROLS'] and
         summary['tools']=={p.name:h for p,h in S['TOOLS'].items()},'Different scan')
    pinned(folder/'build-info/89951eb7eda45bda.json', AST, 32<<20)
    return json.loads(pinned(folder/'slither.json',summary['report_sha256'],128<<20))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--capture',type=Path,help='Original pinned private scan only, refuses overwrites')
    mode.add_argument('--compare',type=Path,help='Independent fresh private scan')
    parser.add_argument('--export',type=Path,help='Optional fresh local expanded matcher review')
    args=parser.parse_args()
    pins=S['release']()
    index, projection = DEST/'INDEX.json', DEST/'detectors.json.gz'
    if args.capture:
        packet=capture(args.capture,pins)
        raw=gzip.compress(compact(packet),compresslevel=9,mtime=0)
        need(sha(raw)==PROJECTION, 'Captured projection changed, check Python/gzip version')
    else:
        raw = pinned(projection, PROJECTION)
        with gzip.open(io.BytesIO(raw),'rb') as f:
            data=f.read((2<<20)+1)
        need(len(data)<=2<<20,'Projection size')
        packet=json.loads(data)
    other=checked_scan(args.compare,pins) if args.compare else None
    review, stats = replay(packet,other)
    expected=describe(packet,raw,stats)
    if args.capture:
        DEST.mkdir(exist_ok=True)
        with projection.open('xb') as f:
            f.write(raw)
        S['write'](index,expected)
    else:
        need(compact(json.loads(index.read_bytes()))==compact(expected), 'Evidence changed')
    if args.export:
        S['write'](args.export,review)
    print(stats['total'],'covered,',stats['direct_contexts'],'direct,',stats['exact_reuse'],'exact reuses')


PROJECTION = '5901dce7141fceab13700b2a1e6326f4a341ea0dc2e8ce883eabd3bf56cce316'
if __name__=='__main__':
    main()
