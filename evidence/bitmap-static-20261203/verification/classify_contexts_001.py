"""Classify one already-completed source-bound scan; never run analysis/tests.

This is a work queue, not a findings review or coverage approval. The existing
strict checker owns all finding normalization. New dispositions require humans.
"""
import argparse
from collections import Counter
import gzip
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / 'scripts/check-slither-review.py'
CHECKER_SHA = '3db18856ddff16c2bb42d7183e967f3829832e9e157c5eba9437969ef2620c93'
PRIOR = ROOT / 'reports/activation-final-six-20261118/static-review.json'
PRIOR_SHA = 'a412c7d94917f1bdfd60a2adfa11dd3b2099e368b7c8769cc05a2db04388b9da'
BUILD = ROOT / 'evidence/activation-q03-20261202/build'
BUILD_SHA = 'a662db79f6bfcb600e3e200dbf216915e5a5709e7ad14b34901178f76cf4ce69'
INPUT_GZ_SHA = '5937ca7e8b735d983ee70af06676675536ce6be016437af30a7459707a105189'
INPUT_SHA = '3f749780be7db0bfd0e3828d3a8761f423220a94087ef05a21051c3f3bee04e1'
OUTPUT_SHA = '4f138f57851613554eda09521fca80d2e8b34cec6c77d01185b27eed67f4f2a4'
LIBRARY = 'src/libraries/ExactRoyaltyAllocation.sol'
ROYALTY = 'src/ZZZRoyaltyRewards.sol'
ALLOWED_DISPOSITIONS = {'false_positive', 'accepted_risk', 'informational'}
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def raw(path, maximum, expected=None):
    path = Path(path).resolve()
    need(path.is_relative_to(ROOT), 'Input must stay inside the checkout')
    with path.open('rb') as handle:
        value = handle.read(maximum + 1)
    need(len(value) <= maximum, 'Input exceeds its offline bound')
    if expected is not None:
        need(sha(value) == expected, 'External input pin differs')
    return value


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def decode(value):
    def finite(text):
        value = float(text)
        need(math.isfinite(value), 'Nonfinite JSON value')
        return value
    return json.loads(value.decode('utf-8-sig'), object_pairs_hook=unique,
        parse_constant=lambda _: need(False, 'Nonfinite JSON value'), parse_float=finite)


def save(folder, name, value):
    value = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    need(len(value) <= 8 * 1024 * 1024, 'Offline classification output exceeds bound')
    with (folder / name).open('xb') as handle:
        handle.write(value)
    return {'path': name, 'sha256': sha(value), 'bytes': len(value)}


def paths(description):
    return sorted(set(re.findall(r'src/[A-Za-z0-9_./-]+\.sol', description)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--report-sha256', required=True)
    parser.add_argument('--execution', required=True, type=Path)
    parser.add_argument('--execution-sha256', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    need(output.is_relative_to(ROOT / 'cache-bitmap-static-20261203'), 'Output must be a NEW private classification directory')
    need(not output.exists(), 'Preserve every old output')
    raw(CHECKER, 64 * 1024, CHECKER_SHA)
    spec = importlib.util.spec_from_file_location('strict_current_static_matcher', CHECKER)
    checker = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT))
    spec.loader.exec_module(checker)
    prior = decode(raw(PRIOR, 4 * 1024 * 1024, PRIOR_SHA))
    build = decode(raw(BUILD / 'normal-size-evidence.json', 1024 * 1024, BUILD_SHA))
    need(build['all_pass'] is True and build['candidate_build_id'] == 'activation-bitmap-20261202', 'Wrong admitted normal build')
    inp_raw = gzip.decompress(raw(BUILD / 'compiler-input.json.gz', 1024 * 1024, INPUT_GZ_SHA))
    need(len(inp_raw) <= 4 * 1024 * 1024 and sha(inp_raw) == INPUT_SHA, 'Wrong closed normal compiler input')
    inp = decode(inp_raw)
    need(len(inp['sources']) == 100, 'Closed build source inventory differs')
    compiler_sources = {}
    for name, row in inp['sources'].items():
        current = raw(ROOT / name, 2 * 1024 * 1024)
        need(current == row['content'].encode('utf-8'), 'Current bytes differ from admitted compiler content')
        compiler_sources[name] = sha(current)
    report_bytes = raw(args.report, 128 * 1024 * 1024, args.report_sha256)
    execution_bytes = raw(args.execution, 2 * 1024 * 1024, args.execution_sha256)
    report, execution = decode(report_bytes), decode(execution_bytes)
    need(report.get('success') is True and not report.get('error'), 'Analyzer did not complete successfully')
    need(execution.get('analyzer_success') is True and not execution.get('analyzer_error'), 'Actual analyzer execution did not succeed')
    need(execution['raw_report_sha256'] == sha(report_bytes), 'Execution does not bind this actual report')
    need(execution['compiler_input_sha256'] == INPUT_SHA and execution['compiler_output_sha256'] == OUTPUT_SHA,
         'Actual scan does not bind the admitted normal artifacts')
    need(execution['compiler_reinvocation_requested'] is False and execution['ignorecompile_branch_reviewed_to_skip_build_and_clean'] is True,
         'This classification expects reuse of the admitted compiler artifacts')
    need(execution['scan_complete'] is True and execution['build_bundle_unchanged'] is True
         and execution['tool_sources_unchanged'] is True, 'Actual scan provenance bracket did not complete')
    need(execution['source_unchanged'] is True and execution['source_before'] == execution['source_after'],
         'Analyzer source bracket changed')
    current_sources = {p.relative_to(ROOT).as_posix(): checker.source_hash(p)
                       for p in (ROOT / 'src').rglob('*.sol')}
    current_sources.update({p: checker.source_hash(ROOT / p) for p in ('foundry.toml', 'package-lock.json', 'slither.config.json')})
    need(set(current_sources) == set(prior['source_sha256_lf']), 'Project/toolchain inventory changed')
    for name in current_sources:
        need(execution['source_before'][name] == sha(raw(ROOT / name, 2 * 1024 * 1024)),
             'Actual scan bracket does not match current raw source')
    need(all(execution['source_before'][name] == value for name, value in compiler_sources.items()),
         'Actual scan does not bracket all100 compiled source/dependency bytes')
    changed = {name: {'previous_lf_sha256': old, 'current_lf_sha256': current_sources[name]}
               for name, old in prior['source_sha256_lf'].items() if old != current_sources[name]}
    need(set(changed) == {LIBRARY}, 'Unexpected changed source requires an expanded review plan')
    previous = {}
    for row in prior['findings']:
        fp = checker.fingerprint(row)
        need(fp == row['fingerprint'] and fp not in previous, 'Historical finding identity is not unique/exact')
        pp = paths(checker.normalized_description(row))
        need(pp and pp == row['referenced_paths'], 'Historical referenced path annotation differs')
        need(row['referenced_source_sha256_lf'] == {p: prior['source_sha256_lf'][p] for p in pp},
             'Historical referenced source annotation differs')
        need(row['disposition'] in ALLOWED_DISPOSITIONS and row['rationale'].strip(), 'Historical review unresolved')
        previous[fp] = row
    incoming = report.get('results', {}).get('detectors')
    need(isinstance(incoming, list), 'Missing actual detector list')
    need(execution.get('detector_count') == len(incoming), 'Execution detector count differs')
    seen, fresh, reuse = set(), [], []
    for index, finding in enumerate(incoming):
        fp = checker.fingerprint(finding)
        need(fp not in seen, 'Duplicate actual analyzer fingerprint')
        seen.add(fp)
        description = checker.normalized_description(finding)
        pp = paths(description)
        need(all(p in current_sources for p in pp), 'Finding references an unbound project source')
        reasons = []
        if LIBRARY in pp:
            reasons.append('changed_bitmap_library_direct_context')
        if ROYALTY in pp:
            reasons.append('royalty_transitive_bitmap_storage_and_entitlement_context')
        if fp not in previous:
            reasons.append('new_or_moved_classification_description_or_location')
        if not pp:
            reasons.append('no_description_referenced_project_source_for_exact_reuse')
        if any(p in changed for p in pp) and LIBRARY not in pp:
            reasons.append('changed_description_referenced_source')
        row = dict(current_index=index, fingerprint=fp, check=finding['check'], impact=finding['impact'],
                   confidence=finding['confidence'], description=description, referenced_paths=pp,
                   referenced_source_sha256_lf={p: current_sources[p] for p in pp})
        if reasons:
            row['requires_fresh_individual_assessment'] = reasons
            if fp in previous:
                row['historical_disposition_REFERENCE_ONLY'] = previous[fp]['disposition']
                row['historical_rationale_REFERENCE_ONLY'] = previous[fp]['rationale']
            fresh.append(row)
        else:
            old = previous[fp]
            need(all(current_sources[p] == prior['source_sha256_lf'][p] for p in pp), 'Unsafe exact-source reuse')
            need(old['description'] == description, 'Unexpected noncanonical historical description')
            row.update(historical_disposition=old['disposition'], historical_rationale=old['rationale'],
                historical_review_scope=old.get('review_scope'), historical_comparison=old.get('comparison'),
                reuse_scope='Unique exact normalized fingerprint and every description-referenced LF source unchanged. Prior accepted risks, authority and transitive-context limitations remain. Candidate only, not a new independent or full-transitive assessment.')
            reuse.append(row)
    removed = [dict(fingerprint=fp, check=row['check'], impact=row['impact'], confidence=row['confidence'],
                    description=row['description'], referenced_paths=row['referenced_paths'],
                    previous_disposition=row['disposition'], previous_comparison=row.get('comparison'),
                    meaning='Absent old fingerprint, not proof of vulnerability resolution. Check moved locations or existing narrow write-bundle regrouping against actual new records.')
               for fp, row in previous.items() if fp not in seen]
    need(len(fresh) + len(reuse) == len(incoming), 'Classification is incomplete')
    need(raw(CHECKER, 64 * 1024, CHECKER_SHA) and raw(PRIOR, 4 * 1024 * 1024, PRIOR_SHA), 'Source metadata changed')
    need(all(sha(raw(ROOT / n, 2 * 1024 * 1024)) == h for n, h in compiler_sources.items()), 'Source changed during classification')
    output.mkdir()
    files = [save(output, 'FRESH_CONTEXTS.json', {'count': len(fresh), 'findings': fresh}),
             save(output, 'EXACT_REUSE_CANDIDATES.json', {'count': len(reuse), 'findings': reuse}),
             save(output, 'REMOVED_FINGERPRINTS.json', {'count': len(removed), 'findings': removed})]
    summary = dict(schema=1, classification_complete=True, review_coverage_approved=False,
        independent_audit=False, dispositions_assigned=0, analyzer_or_tests_run_here=0,
        historical_count=len(previous), actual_count=len(incoming), fresh_individual_contexts=len(fresh),
        unique_exact_referenced_source_reuse_candidates=len(reuse), removed_historical_fingerprints=len(removed),
        fresh_by_detector=dict(Counter(r['check'] for r in fresh)),
        fresh_by_reason=dict(Counter(reason for r in fresh for reason in r['requires_fresh_individual_assessment'])),
        removed_by_detector=dict(Counter(r['check'] for r in removed)),
        changed_reviewed_sources=changed, prior_review_sha256=PRIOR_SHA, checker_sha256=CHECKER_SHA,
        actual_report_sha256=sha(report_bytes), actual_execution_sha256=sha(execution_bytes),
        admitted_build_sha256=BUILD_SHA, compiler_input_sha256=INPUT_SHA, compiler_output_sha256=OUTPUT_SHA,
        all100_current_compiler_source_bytes_match=True,
        normalization_policy_unchanged=True, historical_review_and_report_unchanged=True,
        files=files)
    receipt = save(output, 'RESULT.json', summary)
    print(json.dumps(dict(summary, result=receipt), sort_keys=True))


if __name__ == '__main__':
    main()
