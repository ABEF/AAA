"""NEW candidate-source singleton cold checker; historical tool bytes stay fixed."""
import argparse,functools,hashlib,importlib.util,json,re,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
OLD=R/'reports/maximum-workload-20261119/tools/verify_contributions.py'
CASE='max64-twolp-999-opening-zzz-allslow'
SOURCE='test/Q03OpeningAllSlow20261202.t.sol';CONTRACT='Q03OpeningAllSlow20261202Test'
METHOD='testQ03OpeningZZZAllSlowCandidate20261202()'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,value):
 with p.open('x',encoding='utf8',newline='\n')as handle:json.dump(value,handle,indent=2,sort_keys=True);handle.write('\n')

def bitmap_layout(m,normal,normal_result,producer_metadata):
 # These inputs are already externally result-pinned by configure(). Re-read
 # complete source-linked compiler objects rather than trust reported slots.
 compiled=load(normal/'compiler-output.json')['contracts']['src/ZZZRoyaltyRewards.sol']['ZZZRoyaltyRewards']
 meta=json.loads(compiled['metadata'])
 assert all(producer_metadata['sources'][n]['keccak256']==row['keccak256']for n,row in meta['sources'].items())
 layout=compiled['storageLayout'];entry=next(x for x in layout['storage']if x['label']=='enrollment')
 mapping=layout['types'][entry['type']];record=layout['types'][mapping['value']]
 assert mapping['encoding']=='mapping'
 members={x['label']:x for x in record['members']};assert set(members)=={'roundsAt','ends'}
 rounds=layout['types'][members['roundsAt']['type']];ends=layout['types'][members['ends']['type']]
 assert int(members['roundsAt']['slot'])==0 and rounds['encoding']=='mapping'
 assert rounds['label']=='mapping(uint256 => uint256)'and layout['types'][rounds['key']]['numberOfBytes']=='32'and layout['types'][rounds['value']]['numberOfBytes']=='32'
 assert int(members['ends']['slot'])==1 and int(members['ends']['offset'])==0
 assert ends['encoding']=='inplace'and ends['label']=='uint256[4]'and ends['numberOfBytes']=='128'
 assert layout['types'][ends['base']]['label']=='uint256'and layout['types'][ends['base']]['numberOfBytes']=='32'
 return int(entry['slot']),int(members['ends']['slot'])

def bitmap_storage(m,layout,normal_result,alloc,royalty,assets,growth):
 assert growth is False,'This NEW checker admits only the selected preactivation case'
 slot,offset=layout;mask=(1<<256)-1
 stored={int(k,16):int(v,16)for k,v in alloc[royalty].get('storage',{}).items()};rows=[]
 for index,asset in enumerate(assets):
  base=int.from_bytes(m.keccak256(bytes.fromhex(asset[2:]).rjust(32,b'\0')+slot.to_bytes(32,'big')),'big')
  words=[stored.get((base+offset+i)&mask,0)for i in range(4)]
  # 1000..1023 are unused bitmap bit positions (end-1 indexing).
  assert words[3]>>232==0,'Unused high enrollment bits must remain zero'
  ends=[bit+1 for bit in range(1000)if words[bit>>8]&(1<<(bit&255))]
  expected=list(range(1,1000))if index==0 else list(range(8,1000))
  assert ends==expected,'Actual source-specific bitmap boundaries differ from the genuine late-admission population'
  assert ends[-1]==999 and len(ends)==(999 if index==0 else 992),'Highest end must equal preactivation eligibleCount'
  # The first entrant after this snapshot sets end1000, bit999; it is absent.
  assert words[3]&(1<<231)==0,'Dormant entrant already has a birth boundary'
  rows.append({'asset':asset,'boundary_count':len(ends),'first_end':ends[0],'highest_end':ends[-1],
   'expected_eligibleCount':999,'unused_bits1000_through1023_zero':True,'end1000_absent_before_activation':True})
 return {'normal_layout_output_sha256':normal_result['compiler_output_sha256'],'mapping_slot':slot,
  'bitmap_offset':offset,'words':4,'full_uint256_round_coefficients':True,'end_minus_one_bit_indexing':True,
  'assets':rows,'verified_from_authenticated_new_export_storage':True}

def configure(stage,normal_name,expected_normal_sha):
 assert re.fullmatch('producer-[0-9]{3}',stage)and re.fullmatch('normal-[0-9]{3}',normal_name)
 normal=B/normal_name;normal_raw=(normal/'RESULT.json').read_bytes();normal_result=json.loads(normal_raw)
 assert sha(normal_raw)==expected_normal_sha and normal_result['compile_and_size_pass']is True
 assert normal_result['strict_ABI_identical']is True
 assert normal_result['approved_changed_source_sha256'].keys()=={'src/libraries/ExactRoyaltyAllocation.sol'}
 assert all(sha((R/n).read_bytes())==h for n,h in normal_result['compiler_content_sha256'].items())
 assert sha((normal/'compiler-input.json').read_bytes())==normal_result['input_sha256']
 assert sha((normal/'compiler-output.json').read_bytes())==normal_result['compiler_output_sha256']
 # Exact layout deltas remain in the external normal result for explicit root
 # review. This checker independently requires the intended mapping+4word shape.
 sys.path.insert(0,str(R))
 spec=importlib.util.spec_from_file_location('retained_cold_financial_helpers',OLD);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 original_case=m.CASE_POLICY[CASE];m.CASE_POLICY={CASE:original_case};m.MAINTENANCE_LABELS={}
 m.F=B/stage;start_raw=(m.F/'START.json').read_bytes();start=json.loads(start_raw);execution=load(m.F/'EXECUTION.json')
 assert execution['pass']is True and execution['exit_code']==0 and execution['unchanged_old_tests_executed']==0
 assert start['normal_result_sha256']==expected_normal_sha and start['normal_build']==normal_result['candidate_build_id']
 assert start['method']==METHOD and start['source']==SOURCE and start['contract']==CONTRACT
 assert execution['source_after']==start['source_before']and execution['source_bracket_stable']is True
 assert execution['original_checkout_config_unchanged']and execution['candidate_checkout_sources_still_match']
 assert all(sha((m.F/'tree'/n).read_bytes())==h for n,h in start['source_before'].items())
 artifact_raw=(m.F/'producer-artifact.json').read_bytes();assert sha(artifact_raw)==execution['artifact_sha256']
 artifact=json.loads(artifact_raw);metadata=artifact['metadata']
 assert metadata['settings']['compilationTarget']=={SOURCE:CONTRACT}
 assert set(metadata['sources'])==set(start['source_before'])
 assert all(row['keccak256']=='0x'+m.keccak256((m.F/'tree'/n).read_bytes().replace(b'\r\n',b'\n')).hex()for n,row in metadata['sources'].items())
 layout=bitmap_layout(m,normal,normal_result,metadata)
 m.BASELINE={'schema':1,'normal_build':normal_result['candidate_build_id'],'source_sha256':normal_result['source_sha256']}
 m.BASELINE_SHA256=sha(normal_raw);m.START=start;m.START_SHA256=sha(start_raw);m.EXECUTION=execution
 m.ARTIFACT=m.F/'producer-artifact.json';m.ARTIFACT_SHA256=sha(artifact_raw)
 m.RAW_SHA256=sha((m.F/'raw.json').read_bytes());assert m.RAW_SHA256==execution['raw_sha256']
 m.MEASUREMENT_HELPERS={n:sha((R/n).read_bytes())for n in m.MEASUREMENT_HELPER_PATHS}
 # Only the representation-specific raw-storage decoder changes. Original
 # contribution, royalty/outage, residual and trace monetary functions remain.
 m.enrollment_storage=lambda alloc,royalty,assets,growth:bitmap_storage(m,layout,normal_result,alloc,royalty,assets,growth)
 methods=[];logs=[]
 for host,body in load(m.F/'raw.json').items():
  for name,row in body.get('test_results',{}).items():
   assert row['status']=='Success';methods.append(host+':'+name);logs+=row.get('logs',[])
 assert methods==[SOURCE+':'+CONTRACT+':'+METHOD]
 m.PARSED_LOGS=logs;cases=m.parse_logs(logs)
 assert len(cases)==1 and cases[0]['label']==CASE
 cases[0]['source_methods']=methods
 return m,cases[0],normal_result,sha(normal_raw)

def main():
 p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('--normal',required=True);p.add_argument('--normal-result-sha256',required=True);a=p.parse_args()
 m,case,normal,normal_sha=configure(a.stage,a.normal,a.normal_result_sha256)
 out=m.F/'cold-target-001';assert not out.exists();out.mkdir()
 save(out/'CHECKER_START.json',{'schema':1,'case':CASE,'normal_candidate':normal['candidate_build_id'],
  'normal_result_sha256':normal_sha,'checker_sha256':sha(Path(__file__).read_bytes()),'retained_financial_helper_sha256':sha(OLD.read_bytes()),
  'target_only':True,'old_tests_rerun':False,'cap':32000000,'padding_bps':2000,'production_approved':False})
 result=m.owned_case(case,out,m.verify_contribution)
 assert result['owned_node_stopped']is True
 summary={'schema':1,'case':CASE,'normal_candidate':normal['candidate_build_id'],'normal_result_sha256':normal_sha,
  'verification_complete':result['verification_complete'],'meets_32M_full20percent':result['meets_reviewed_execution_profile'],
  'estimated_gas':result.get('estimated_gas'),'padded_gas':result.get('padded_gas'),'trace_gas_distinct_from_estimate':result.get('trace_gas_used'),
  'owned_node_stopped':True,'one_new_candidate_case_only':True,'unchanged_old_suites_executed':0,'production_approved':False}
 save(out/'SUMMARY.json',summary);print(json.dumps(summary,sort_keys=True),flush=True)
 return 0 if summary['verification_complete']else 1
if __name__=='__main__':raise SystemExit(main())
