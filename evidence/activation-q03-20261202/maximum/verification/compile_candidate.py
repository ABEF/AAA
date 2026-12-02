"""One new standard-JSON normal candidate build; no EVM/tests/adoption."""
import argparse,hashlib,importlib.util,json,os,re,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
V=Path('C:/Users/Ali/.codex/visualizations/2026/10/14/01a13899-2be7-76f2-a5d0-72e4804c67b9')
OLD=V/'activation-final-six-20261118/build/final02'
SOLC=V/'toolchain-0.8.26/solc.exe'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,value):
 raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
 with p.open('xb')as handle:handle.write(raw)
def main():
 p=argparse.ArgumentParser();p.add_argument('stage');a=p.parse_args();assert re.fullmatch('normal-[0-9]{3}',a.stage)
 out=B/a.stage;assert not out.exists()
 assert sha(SOLC.read_bytes())=='537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
 assert sha((OLD/'compiler-input.json').read_bytes())=='418c6b8fb7e610b0ecacf1003f137cb23809bd9919af221265c863ce8426f67e'
 assert sha((OLD/'compiler-output.json').read_bytes())=='4614afcbd97bd5d1ced6e68982559256045ef56ec67d632f971d8a590b6eb983'
 data=load(OLD/'compiler-input.json');old=load(OLD/'compiler-output.json');prior=load(OLD/'normal-size-evidence.json')
 assert len(data['sources'])==100 and len(prior['gates'])==48
 baseline=load(V/'maximum-workload-20261119/BASELINE.json')
 actual={n:sha((R/n).read_bytes())for n in data['sources']}
 changes={n:h for n,h in actual.items()if data['sources'][n]['content']!=(R/n).read_bytes().decode('utf8')}
 # This initial branch was explicitly authorized by the parent: one library
 # candidate. A different source set needs a separately reviewed helper/freeze.
 assert set(changes)=={'src/libraries/ExactRoyaltyAllocation.sol'},changes
 assert all(actual[n]==h for n,h in baseline['source_sha256'].items()if n not in changes)
 assert all(sha((R/n).read_bytes())==h for n,h in baseline['protected_sha256'].items())
 assert sha((R/'foundry.toml').read_bytes())==baseline['foundry_toml_sha256']
 for n in data['sources']:data['sources'][n]['content']=(R/n).read_bytes().decode('utf8')
 settings=data['settings'];assert settings==load(OLD/'compiler-input.json')['settings']
 out.mkdir();payload=json.dumps(data,separators=(',',':'),ensure_ascii=True).encode()
 (out/'compiler-input.json').write_bytes(payload)
 start={'schema':1,'kind':'new_Q03_normal_candidate','candidate_build_id':'activation-q03-20261202-'+a.stage,
  'source_sha256':{n:h for n,h in actual.items()if n.startswith('src/')},'compiler_content_sha256':actual,
  'approved_changed_source_sha256':changes,'input_sha256':sha(payload),'compiler_sha256':sha(SOLC.read_bytes()),
  'settings':settings,'runtime_limit_bytes':24576,'initcode_limit_bytes':49152,
  'old_tests_executed':0,'EVM_or_RPC_used':False,'production_approved':False}
 save(out/'START.json',start)
 env={k:v for k,v in os.environ.items()if k.upper()in('SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PATHEXT','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','PROGRAMDATA')}
 env['PATH']=str(SOLC.parent)+os.pathsep+'C:/Windows/System32'
 begin=time.monotonic()
 with(out/'compiler-input.json').open('rb')as inp,(out/'compiler-output.json').open('xb')as stdout,(out/'stderr.txt').open('xb')as stderr:
  process=subprocess.Popen([str(SOLC),'--standard-json'],stdin=inp,stdout=stdout,stderr=stderr,cwd=out,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  save(out/'PID.json',{'owned_pid':process.pid})
  try:code=process.wait(timeout=900)
  except subprocess.TimeoutExpired:process.kill();process.wait(timeout=15);raise
 raw=(out/'compiler-output.json').read_bytes();compiled=json.loads(raw);errors=[e for e in compiled.get('errors',[])if e['severity']=='error']
 save(out/'COMPILER_EXIT.json',{'exit_code':code,'elapsed_seconds':time.monotonic()-begin,'output_sha256':sha(raw),'stderr_sha256':sha((out/'stderr.txt').read_bytes())})
 gates=[];abis=[];layouts=[];details={}
 helper=R/'reports/activation-final-six-20261118/build_final.py'
 spec=importlib.util.spec_from_file_location('retained_normal_compare',helper);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 if not errors:gates,abis,layouts,details=m.compare(data,old,compiled,prior)
 after={n:sha((R/n).read_bytes())for n in actual}
 sizepass=code==0 and not errors and len(gates)==48 and all(x['runtime_ok']and x['creation_ok']for x in gates)
 carrier=None
 if not errors:
  creation=bytes.fromhex(compiled['contracts']['src/ZZZRoyaltyRewards.sol']['ZZZRoyaltyRewards']['evm']['bytecode']['object'])
  parts=[creation[:24573],creation[24573:]]
  carrier={'creation_bytes':len(creation),'creation_with_controller_argument':len(creation)+32,
   'part_payload_bytes':[len(x)for x in parts],'part_runtime_bytes':[len(x)+3 for x in parts],
   'pass':len(creation)+32<=49152 and len(creation)<=2*24573 and all(len(x)+3<=24576 for x in parts)}
 result={**start,'compiler_exit_code':code,'elapsed_seconds':time.monotonic()-begin,'compiler_output_sha256':sha(raw),
  'errors':errors,'gates':gates,'all_48_size_pass':sizepass,'carrier':carrier,
  'closed_sources':set(compiled.get('sources',{}))==set(actual),'actual_source_hashes_stable':actual==after,
  'canonical_ABI_types_identical':bool(abis)and all(x['canonical_signatures_tuple_types_mutability_identical']for x in abis),
  'strict_ABI_identical':bool(abis)and all(x['strictly_identical']for x in abis),
  'semantic_storage_differences':[x for x in layouts if not x['identical']],
  'comparison_helper_sha256':sha(helper.read_bytes()),'pass':False,'candidate_only_not_trusted_or_adopted':True}
 result['compile_and_size_pass']=sizepass and result['closed_sources']and result['actual_source_hashes_stable']and result['canonical_ABI_types_identical']and bool(carrier and carrier['pass'])
 save(out/'ABI_STORAGE_COMPARISON.json',{'abi':abis,'storage':layouts});save(out/'PRIVATE_LAYOUT_DIFFS.json',details);save(out/'RESULT.json',result)
 print(json.dumps({k:result[k]for k in('candidate_build_id','approved_changed_source_sha256','elapsed_seconds','all_48_size_pass','canonical_ABI_types_identical','semantic_storage_differences','carrier','compile_and_size_pass')},sort_keys=True),flush=True)
 return 0 if result['compile_and_size_pass']else 1
if __name__=='__main__':raise SystemExit(main())
