"""Offline curation of the four completed gas cases; no application execution."""
import hashlib
import importlib.util
import json
from pathlib import Path
import datetime

R=Path(__file__).resolve().parents[1]
B=Path(__file__).resolve().parent
E=R/'evidence/q03-fullgraph-20261203'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
load=lambda p:json.loads(Path(p).read_bytes())
def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    assert len(raw)<=1048576
    with path.open('xb')as handle:handle.write(raw)
def copy(source,target):
    raw=source.read_bytes();assert len(raw)<=1048576
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb')as handle:handle.write(raw)
    assert target.read_bytes()==raw
    return {'private_artifact':str(source.relative_to(R)).replace('\\','/'),
            'published_artifact':str(target.relative_to(E)).replace('\\','/'),
            'sha256':sha(raw),'bytes':len(raw)}

summary=load(B/'cases-recovery-001/RESULT.json')
assert summary['complete'] and summary['all_profiles_admitted']
overall=load(B/'reconstruction-001/RESULT.json')
assert overall['complete'] and overall['all_profiles_admitted']
assert load(B/'reconstruction-001/STOP.json')['owned_node_stopped']
assert load(B/'reconstruction-001/STOP.json')['pending']is None
cases=[];copies=[]
for name in ('opening-ZZZ','opening-ETH','growth-ETH','growth-ZZZ'):
    folder=B/'cases-recovery-001'/name
    result=load(folder/'RESULT.json');financial=load(folder/'FINANCIAL_VERIFICATION.json');rights=load(folder/'RIGHTS_VERIFICATION.json')
    assert result['case']==name and all(result[k]for k in('admitted','actual_receipt_committed','rights_checked'))
    assert result['cap']==32000000 and result['padding_bps']==2000
    assert result['padded_gas']==(result['estimated_gas']*120+99)//100<=32000000
    assert financial['verified'] and financial['cold_estimate']==result['estimated_gas']
    assert financial['actual_monetary_receipt_matches_padded_trace']
    before=financial['pre_actual_physical']['group'];after=financial['post_actual_physical']['group']
    assert all(before[i]==after[i]for i in(0,1,5,6,7)), 'Contribution must not recenter/replace/reset shared LP'
    assert financial['residual_financial_trace']['verified']
    assert rights['summary']['pass'] and rights['summary']['NFTs']==1000
    assert rights['summary']['actual_royalty_claimable_views']==65000
    assert rights['summary']['actual_LP_claimable_views']==2000
    assert len(rights['royalty_rows'])==len(rights['LP_rows'])==1000
    assert sha((folder/'FINANCIAL_VERIFICATION.json').read_bytes())==result['financial_verification_sha256']
    assert sha((folder/'RIGHTS_VERIFICATION.json').read_bytes())==result['rights_verification_sha256']
    for source,dest in (('RESULT.json','RESULT.json'),('FINANCIAL_VERIFICATION.json','FINANCIAL.json'),('RIGHTS_VERIFICATION.json','RIGHTS.json')):
        copies.append(copy(folder/source,E/'cases'/name/dest))
    cases.append({'case':name,'estimate':result['estimated_gas'],'full20_percent_padded':result['padded_gas'],
      'actual_receipt_gas':result['actual_receipt_gas'],'trace_gas_separate':result['trace_gas_distinct_from_estimate'],
      'margin_to32M':32000000-result['padded_gas'],'transaction_hash_local_only':result['transaction_hash'],
      'exact_existing_ZZZ_approval_reused':result['confirmed_existing_approval_reused'],
      'all1000_rights_checked':True,'pool_main_geometry_and_clock_unchanged':True})
for source,dest in ((B/'preflight-002/RESULT.json','CONSTRUCTION.json'),
                    (B/'hybrid-001/HYBRID_RESULT.json','HYBRID.json'),
                    (B/'reconstruction-001/STATE_EQUIVALENCE.json','STATE_EQUIVALENCE.json'),
                    (B/'reconstruction-001/CALLER_SMOKE.json','CALLER_CONTEXT_SMOKE.json'),
                    (B/'reconstruction-001/STOP.json','CLEANUP.json')):
    copies.append(copy(source,E/dest))
sources=[]
for name in ('run_reconstruction.py','gas_financial_v2.py','case_runner_v2.py'):
    source=B/name;target=E/'verification/fixture'/name
    copies.append(copy(source,target));sources.append({'original_path':str(source.relative_to(R)).replace('\\','/'),
        'published_snapshot':str(target.relative_to(E)).replace('\\','/'),'sha256':sha(source.read_bytes())})
copy(B/'RECOVERY_CASE_SOURCES_READY.json',E/'RECOVERY_SOURCE_HANDOFF.json')
save(E/'SOURCE_RECOVERY.json',{'schema':1,'sources':sources,
    'private_reconstruction_plan_sha256':sha((B/'RECONSTRUCTION_PLAN_PRIVATE.json').read_bytes()),
    'raw_transaction_recovery_plan_kept_private':True,'old_failed_source_snapshots_unchanged':True,
    'original_path_semantics':'Executed in the original private cache layout; snapshots are evidence, not installed operating CLIs.'})
worst=max(cases,key=lambda row:row['full20_percent_padded'])
save(E/'GAS_AND_SCOPE.json',{'schema':1,'pass':True,'normal_build':'activation-bitmap-20261202',
    'cases':cases,'case_count':4,'unchanged_cap':32000000,'unchanged_padding_bps':2000,
    'worst_case':worst['case'],'worst_padded_gas':worst['full20_percent_padded'],
    'minimum_remaining_margin':worst['margin_to32M'],
    'per_case_royalty_claimable_views':65000,'per_case_LP_claimable_views':2000,
    'these_are_repeated_checks_of1000_NFTs_not4000_distinct_NFTs':True,
    'all_four_preserve_main_ID_pool_range_centre_clock_and_residual_identity':True,
    'individual_royalty_entitlements_independently_modeled':True,
    'individual_LP_entitlements_observed_and_globally_reconciled_not_independently_recomputed':True,
    'holder_claim_or_payout_transactions_in_this_qualification':0,
    'unchanged_contract_browser_keeper_suites_rerun':0,'production_compiles':0,
    'reconstruction_known_included_transactions_not_additional_coverage':986,
    'original_header_history_reconstruction_claimed':False,
    'source_profile_adoption_public_provider_fee_or_deployment_approval':False,
    'production_contract_or_economic_changes':False,'public_transactions':0,
    'legacy12M_defaults_changed':False,'fixtures':'See PLAN.json and RECOVERY_PLAN.json; controlled feeds/VRF/SeaDrop, synthetic native state/depth, one incumbent plus entrant, zero synthetic protocol fee.',
    'production_approved':False})
save(E/'PUBLIC_COPY_VERIFICATION.json',{'schema':1,'copies':copies,
     'all_byte_exact':True,'raw_states_runtime_bodies_operational_configs_and_signer_secrets_copied':False})
# Source identity is refreshed offline after actual EVM work; no old suite rerun.
spec=importlib.util.spec_from_file_location('q03_final_normal_bracket',E/'verification/verify_runtime.py')
normal=importlib.util.module_from_spec(spec);spec.loader.exec_module(normal)
bundle=normal.Normal();bundle.unchanged()
size=load(R/'evidence/activation-q03-20261202/build/normal-size-evidence.json')
assert all(sha((R/name).read_bytes())==pin for name,pin in size['build_input_sha256'].items())
save(E/'FINAL_SOURCE_BRACKET.json',{'schema':1,'all100_normal_sources_exact':True,
    'all4_build_controls_exact':True,'normal_build':normal.PROFILE,'normal_bundle_pins':normal.PINS,
    'source_sha256':bundle.sources,'compiler_EVM_RPC_or_test_used_for_this_check':False})
print(json.dumps({'all_four_pass':True,'worst_padded':worst['full20_percent_padded'],'margin':worst['margin_to32M'],
                  'byte_exact_public_proofs':len(copies),'normal_source_bracket':True}))
