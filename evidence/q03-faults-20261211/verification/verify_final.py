"""Final offline source, profile and preservation bracket; no EVM/RPC/tests."""
import collections,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_bytes())

def main():
 result=load(B/'RESULT.json');summary=load(B/'SCENARIO_SUMMARY.json')
 assert result['pass'] and len(result['cases'])==5
 sources=load(B/'READY.json')['sources'];assert all(H(B/name)==pin for name,pin in sources.items())
 assert H(B/'run_fault_reconstruction.py')==load(B/'READY.json')['adapter_sha256']
 original=load(R/'evidence/q03-fullgraph-20261203/FINAL_SOURCE_BRACKET.json')
 assert len(original['source_sha256'])==100
 for name,pin in original['source_sha256'].items():assert H(R/name)==pin,name
 controls=load(R/'evidence/activation-q03-20261202/build/normal-size-evidence.json')['build_input_sha256']
 assert len(controls)==4 and all(H(R/name)==pin for name,pin in controls.items())
 protected={'reports/source-checks.json':'049dca6943d06ba63de682dc8cdec2cf3935af1dc2e5479e9f3cf14e1af793c4','scripts/run-fork-checks.py':'875d27fb56963d92e6e7ec25b9f296b5559b830e007ad411afb856f0f0226f1b','tests_python/test_fork_runner.py':'6d50a612ec490ec0f3754d930ac6610173d96d0a684bbc5e4894eaedf4d9abc9','tests_python/test_frontend_history.py':'361f6a56153a4b3041b5b6f7eaaf399fea063bae9f46299da71397a08540c7eb'}
 assert all(H(R/name)==pin for name,pin in protected.items())
 cleanup=load(B/'reconstruction-001/node/cleanup.json');stop=load(B/'reconstruction-001/STOP.json')
 assert cleanup['owned_node_stopped'] and cleanup['pending_submission']is None and stop['owned_node_stopped']and stop['pending']is None
 setups=load(B/'reconstruction-001/setup-transactions.json')
 claims=[x for x in setups if x['label'].startswith('actual royalty claim NFT')]
 syncs=[x for x in setups if x['label'].startswith('configure:royalties:sync')]
 transfers=[x for x in setups if x['label'].startswith('actual NFT ownership transfer')]
 assert len(claims)==15 and len(transfers)==2
 for rows,cap,padding in((claims,12000000,2000),(syncs,24000000,2500)):
  for row in rows:
   assert row['cap']==cap and row['padding_bps']==padding
   assert row['padded_gas']==(row['estimate']*(10000+padding)+9999)//10000<=cap
   assert int(row['submitted']['gas'],16)==row['padded_gas']and int(row['receipt']['status'],16)==1
 cases=[]
 for name,row in result['cases'].items():
  assert row['cap']==32000000 and row['padding_bps']==2000 and row['admitted']
  assert row['padded_gas']==(row['estimated_gas']*120+99)//100<=32000000
  folder=B/'cases'/name
  assert H(folder/'FINANCIAL_VERIFICATION.json')==row['financial_sha256']
  cases.append({'case':name,'estimate':row['estimated_gas'],'padded_gas':row['padded_gas'],'actual_receipt_gas':row['actual_receipt_gas'],'margin_to32M':32000000-row['padded_gas']})
 final=[]
 for prefix in('A','B','C'):
  proof=load(B/(prefix+'-final/SUMMARY.json'))
  assert proof['pass']and proof['NFTs']==1000 and proof['actual_royalty_views']==65000 and proof['actual_LP_views']==2000 and not proof['unavailable_assets']
  for item in proof['royalty_rows']:
   p=B/(prefix+'-final')/item['path'];assert H(p)==item['sha256']and p.stat().st_size<=1048576
  assert H(B/(prefix+'-final/LP_ROWS.json'))==proof['LP_rows_sha256']
  final.append({'scenario':prefix,'all1000_royalty_views':65000,'LP_views':2000,'proof_sha256':H(B/(prefix+'-final/SUMMARY.json'))})
 wide=summary['B-wide-books'];assert len(wide)==64 and all(int(x['actual_wide_rounds'])>=2**223 and x['actual_wide_rounds']==x['independent_rounds']and int(x['actual_packed'],16)>>255==1 for x in wide)
 note={'schema':1,'kind':'offline_final_Q03_fault_aged_state_scope_and_preservation','pass':True,'normal_build':'activation-bitmap-20261202','normal100_sources_unchanged':True,'four_build_controls_unchanged':True,'normal_source_pins':original['source_sha256'],'build_control_pins':controls,'protected_four_unchanged':protected,'actual_executed_new_sources':sources,'adapter_sha256':H(B/'run_fault_reconstruction.py'),'original_adapter_source_sha256':load(B/'ADAPTER_PLAN.json')['original_driver_sha256'],'all5_NEW_profiles_pass':True,'cases':cases,'new_subset_worst_padded':max(x['padded_gas']for x in cases),'new_subset_minimum_margin':min(x['margin_to32M']for x in cases),'original_healthy_Dec3_worst_padded_separate_scope':27622400,'actual_claim_transactions':15,'actual_claim_cap':12000000,'actual_claim_padding_bps':2000,'standalone_sync_transactions':len(syncs),'actual_sync_cap':24000000,'actual_sync_padding_bps':2500,'actual_NFT_transfers':2,'new_fixture_setup_included_transactions':len(setups),'new_Entry_included_transactions':5,'known_included_setup_reconstruction_transactions':986,'no_old_case_or_unchanged_suite_rerun':True,'final_NFT_proofs':final,'same1000_NFTs_in_three_branches_not3000_distinct_NFTs':True,'all64_book_coefficients_cross223bits_via_real_receipts':True,'organic_days':30,'limits':'Fixed mixed1499/1500 ticket cohorts, actual large controlled-token amounts and organic30day cycles; not lifetime/mod256/homogeneous-GCD/provider/general-token support or sustained-service proof. LP individual claimable values are observed and globally reconciled, not independent per-NFT LP formula proofs.','cleanup':cleanup,'stop':stop,'runtime_RPC_capture_private_sha256':H(B/'reconstruction-001/node/rpc-records.json.gz'),'new_setup_receipt_journal_private_sha256':H(B/'reconstruction-001/setup-transactions.json'),'actual_claim_raw_balance_deltas_independently_reviewed_here':False,'public_transactions':0,'production_approved':False,'no_new_EVM_RPC_network_tests':True}
 with(B/'FINAL_SCOPE_AND_PRESERVATION.json').open('x',encoding='utf-8')as h:json.dump(note,h,indent=2,sort_keys=True);h.write('\n')
 print(json.dumps({'pass':True,'five_NEW_cases':True,'new_worst_padded':note['new_subset_worst_padded'],'new_margin':note['new_subset_minimum_margin'],'actual_claims':15,'actual_syncs':len(syncs),'actual_setup_rows':len(setups),'normal100_and_controls4_exact':True,'owned_node_stopped':True,'pending':None,'sha256':H(B/'FINAL_SCOPE_AND_PRESERVATION.json')}))
if __name__=='__main__':main()
