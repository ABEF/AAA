"""Publish the completed scan and individually reviewed delta; never rescan."""
from collections import Counter
import copy
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = Path(__file__).resolve().parent
RUN = PRIVATE / 'run-001'
PUBLIC = ROOT / 'evidence/bitmap-static-20261203'
PRIOR = ROOT / 'reports/activation-final-six-20261118/static-review.json'
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode('utf8')


def save(name, value):
    path = PUBLIC / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(encode(value))


def copy_file(source, name):
    path = PUBLIC / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(source.read_bytes())


def main():
    assert not PUBLIC.exists()
    checker_path = ROOT / 'scripts/check-slither-review.py'
    assert sha(checker_path.read_bytes()) == '3db18856ddff16c2bb42d7183e967f3829832e9e157c5eba9437969ef2620c93'
    assert sha(PRIOR.read_bytes()) == 'a412c7d94917f1bdfd60a2adfa11dd3b2099e368b7c8769cc05a2db04388b9da'
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location('bitmap_original_strict_checker', checker_path)
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    execution = load(RUN / 'EXECUTION.json')
    assert execution['scan_complete'] and execution['analyzer_success'] and not execution['analyzer_error']
    assert execution['analyzer_exit_code'] in (0, 255, 4294967295)
    assert execution['source_unchanged'] and execution['build_bundle_unchanged'] and execution['tool_sources_unchanged']
    assert not execution['compiler_reinvocation_requested']
    assert execution['ignorecompile_branch_reviewed_to_skip_build_and_clean']
    report_bytes = (RUN / 'slither.json').read_bytes()
    assert sha(report_bytes) == execution['raw_report_sha256']
    raw = json.loads(report_bytes)
    assert raw['success'] is True and not raw.get('error')
    actual = raw['results']['detectors']
    assert len(actual) == 604
    classifier = load(PRIVATE / 'classification-001/RESULT.json')
    assert classifier['classification_complete'] and classifier['actual_report_sha256'] == sha(report_bytes)
    assert classifier['actual_execution_sha256'] == sha((RUN / 'EXECUTION.json').read_bytes())
    current_sources = {name: checker.source_hash(ROOT / name) for name in load(PRIOR)['source_sha256_lf']}
    assert len(current_sources) == 64
    normal = load(ROOT / 'evidence/activation-q03-20261202/build/normal-size-evidence.json')
    assert normal['candidate_build_id'] == 'activation-bitmap-20261202' and normal['pass']
    assert all(sha((ROOT / name).read_bytes()) == pin for name, pin in normal['compiler_content_sha256'].items())
    prior = load(PRIOR)
    old = {row['fingerprint']: row for row in prior['findings']}
    fresh = {}
    for name in ('LIBRARY_ASSESSMENTS.json', 'ROYALTY_ASSESSMENTS.json'):
        assessment = load(PRIVATE / name)
        assert not assessment.get('confirmed_new_defects', [])
        assert assessment.get('count', assessment.get('finding_count')) == len(assessment['findings'])
        for row in assessment['findings']:
            assert row['fingerprint'] not in fresh
            fresh[row['fingerprint']] = copy.deepcopy(row)
    assert len(fresh) == 40
    reuse = {row['fingerprint']: row for row in load(PRIVATE / 'classification-001/EXACT_REUSE_CANDIDATES.json')['findings']}
    assert len(reuse) == 564 and not (fresh.keys() & reuse.keys())
    all_rows = []
    for finding in actual:
        fp = checker.fingerprint(finding)
        description = checker.normalized_description(finding)
        paths = sorted(set(re.findall(r'src/[A-Za-z0-9_./-]+\.sol', description)))
        assert paths
        if fp in fresh:
            row = fresh[fp]
            assert row['description'] == description
            assert row['referenced_paths'] == paths
            assert row['referenced_source_sha256_lf'] == {name: current_sources[name] for name in paths}
            assert all(row[field] == finding[field] for field in ('check', 'impact', 'confidence'))
            if 'comparison' in row:
                # The assessor used this label for its prose context comparison.
                # The checker reserves it for its narrow write-bundle enum.
                assert row['comparison'].startswith('Compared F6 source at6c06cdb')
                row['context_comparison'] = row.pop('comparison')
            row['review_scope'] = 'Fresh current-source individual assessment for this actual record; not independent audit or universal exploit absence.'
            if fp in old and 'comparison' in old[fp]:
                row['comparison'] = old[fp]['comparison']
        else:
            assert fp in reuse and fp in old
            assert old[fp]['description'] == description
            assert all(current_sources[name] == prior['source_sha256_lf'][name] for name in paths)
            row = copy.deepcopy(old[fp])
            row.update(description=description, referenced_paths=paths,
                referenced_source_sha256_lf={name: current_sources[name] for name in paths},
                prior_review='reports/activation-final-six-20261118/static-review.json',
                prior_fingerprint=fp,
                review_scope='Unique exact normalized fingerprint and every description-referenced LF source unchanged. Prior accepted risks, authority and transitive-context limitations remain; not a new independent or full-transitive review.')
        assert row['disposition'] in ('false_positive', 'accepted_risk', 'informational')
        assert isinstance(row['rationale'], str) and row['rationale'].strip()
        assert row['fingerprint'] == checker.fingerprint(row)
        all_rows.append(row)
    assert len({row['fingerprint'] for row in all_rows}) == 604
    projection = {'success': True, 'error': None, 'results': {'detectors': [
        {field: finding[field] for field in ('check', 'impact', 'confidence', 'description')}
        for finding in actual]}, 'projection': {
        'kind': 'Complete actual detector identity/text projection, not a rescan or a synthetic clean report',
        'detector_count': 604, 'original_report_sha256': sha(report_bytes),
        'retains_every_record_in_original_order': True,
        'retains_exact_detector_classification_and_description': True,
        'omitted_only': ['repeated supporting element/AST metadata', 'compilation objects already bound by the accepted normal bundle']}}
    assert [checker.fingerprint(row) for row in projection['results']['detectors']] == [checker.fingerprint(row) for row in actual]
    projection_bytes = encode(projection)
    projection_gz = gzip.compress(projection_bytes, mtime=0)
    review = {
        'analyzer': 'Slither0.11.6/crytic-compile0.4.2', 'date': '2026-12-03',
        'independent_audit': False,
        'reviewer': 'Internal source-specific review:40 fresh individual contexts (10 bitmap library and30 royalty transitive) plus564 unique exact-description/referenced-source reuses. Not independent audit or exploit absence.',
        'source_sha256_lf': dict(sorted(current_sources.items())), 'findings': all_rows,
        'scope': {
            'build': 'activation-bitmap-20261202', 'factory_payload_version': 7,
            'royalty_allocation_version': 2, 'solidity_sources': 61, 'compiler_input_sources': 100,
            'normal_gates_reused_unchanged': 48, 'actual_analyzer': True,
            'compiler_reinvocation_requested': False,
            'ignorecompile_branch_reviewed_to_skip_build_and_clean': True,
            'process_monitoring_used_to_count_compilers': False,
            'compiler_input_sha256': execution['compiler_input_sha256'],
            'compiler_output_sha256': execution['compiler_output_sha256'],
            'build_info_sha256': execution['build_info_sha256'],
            'all100_compiler_source_raw_hashes_rechecked': normal['compiler_content_sha256'],
            'source_tool_build_brackets_unchanged': True,
            'individually_current_records': 40, 'library_records': 10, 'royalty_transitive_records': 30,
            'unique_exact_reused': 564, 'total': 604,
            'prior_review': 'reports/activation-final-six-20261118/static-review.json',
            'prior_review_sha256_raw': sha(PRIOR.read_bytes()),
            'removed_prior_fingerprints': 7,
            'removed_record_meaning': 'Moved/changed code and locations, not seven vulnerability fixes.',
            'raw_analyzer_report_sha256': sha(report_bytes),
            'raw_analyzer_log_sha256': execution['raw_log_sha256'],
            'analyzer_exit_code': execution['analyzer_exit_code'],
            'exit_note': 'Windows findings-present4294967295 retained; JSON success/no error and full review coverage checked separately. No exit status is relabelled0.',
            'strict_input_projection': {'path': 'evidence/bitmap-static-20261203/static-input.json.gz',
                'gzip_sha256': sha(projection_gz), 'decompressed_sha256': sha(projection_bytes),
                'retains_all_detector_records': True},
            'matcher_policy_changed': False, 'no_unreviewed_findings_ignored': True,
            'unchanged_tests_rerun': 0, 'Solidity_or_ledger_or_safeguard_changes': False,
            'not_qualified': ['independent audit or exploit absence', 'all transitive mutable dependencies',
                'all market/workload/provider/complete-fee cases', 'deployment/sealing/signing/service adoption'],
            'assembly_scope': 'Explicit caller/domain/typed-slot/memory/width proofs inspected. Analyzer cannot infer all assembly effects; more/fewer alerts do not count vulnerabilities.'}}
    assert checker.check(raw, review) == [], checker.check(raw, review)
    assert checker.check(projection, review) == [], checker.check(projection, review)
    PUBLIC.mkdir()
    save('static-review.json', review)
    with (PUBLIC / 'static-input.json.gz').open('xb') as stream:
        stream.write(projection_gz)
    for name in ('LIBRARY_ASSESSMENTS.json', 'ROYALTY_ASSESSMENTS.json', 'COMPILER_DELTA_REVIEW.json'):
        copy_file(PRIVATE / name, name)
    for name in ('RESULT.json', 'REMOVED_FINGERPRINTS.json'):
        copy_file(PRIVATE / 'classification-001' / name, 'classification/' + name)
    save('EXACT_REUSE_PROOF.json', {'count': 564, 'prior_review_sha256': sha(PRIOR.read_bytes()),
        'rule': 'Every unique exact fingerprint and all description-referenced LF source hashes checked. Accepted risks/transitive limits retained.',
        'records': [{field: row[field] for field in ('fingerprint', 'check', 'referenced_paths', 'referenced_source_sha256_lf')} for row in reuse.values()]})
    copy_file(RUN / 'EXECUTION.json', 'EXECUTION.json')
    copy_file(RUN / 'versions.txt', 'versions.txt')
    copy_file(PRIVATE / 'run_static_bitmap.py', 'verification/run_static_bitmap.py')
    copy_file(PRIVATE / 'classify_contexts_001.py', 'verification/classify_contexts_001.py')
    copy_file(PRIVATE / 'assess_library.py', 'verification/assess_library.py')
    copy_file(Path(__file__), 'verification/publish_review.py')
    with (PUBLIC / 'slither.log.gz').open('xb') as stream:
        stream.write(gzip.compress((RUN / 'slither.log').read_bytes(), mtime=0))
    result = {'schema': 1, 'actual_analyzer_success': True, 'total_records': 604,
        'fresh_individual_records': 40, 'unique_exact_referenced_source_reuses': 564,
        'dispositions': dict(Counter(row['disposition'] for row in all_rows)),
        'current_two_high_shift_records': 'source-specific false_positive, retained with rationale',
        'confirmed_new_bitmap_defects': 0, 'raw_and_complete_projection_strict_checks_pass': True,
        'normal_source100_and_size48_reused_exactly': True, 'normal_settings_or_limits_changed': False,
        'matcher_policy_changed': False, 'default_adoption_pending': True,
        'analyzer_exit_code': execution['analyzer_exit_code'], 'scan_seconds': execution['elapsed_seconds'],
        'independent_audit': False, 'production_approved': False,
        'static_review_sha256': sha((PUBLIC / 'static-review.json').read_bytes()),
        'projection_gzip_sha256': sha(projection_gz)}
    save('REVIEW_COVERAGE.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
