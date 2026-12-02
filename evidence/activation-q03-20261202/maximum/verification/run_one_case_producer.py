"""NEW isolated source-bound producer; no old test or checkout configuration edits."""
import argparse,gzip,hashlib,importlib.util,json,os,re,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
V=Path('C:/Users/Ali/.codex/visualizations/2026/10/14/01a13899-2be7-76f2-a5d0-72e4804c67b9')
OLD=V/'maximum-workload-20261119/producer06'
METHOD='testQ03OpeningZZZAllSlowCandidate20261202()'
CONTRACT='Q03OpeningAllSlow20261202Test';SOURCE='test/Q03OpeningAllSlow20261202.t.sol'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(p,value):
 with p.open('x',encoding='utf8',newline='\n')as handle:json.dump(value,handle,indent=2,sort_keys=True);handle.write('\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('--normal',required=True);p.add_argument('--normal-result-sha256',required=True);a=p.parse_args()
 assert re.fullmatch('producer-[0-9]{3}',a.stage)and re.fullmatch('normal-[0-9]{3}',a.normal)
 normal=B/a.normal;result=load(normal/'RESULT.json')
 assert sha((normal/'RESULT.json').read_bytes())==a.normal_result_sha256 and result['compile_and_size_pass']is True
 assert all(sha((R/n).read_bytes())==h for n,h in result['compiler_content_sha256'].items())
 assert result['strict_ABI_identical']is True
 # The accepted external result digest is an explicit private candidate
 # review, never a trusted build registration or an old profile rewrite.
 d=B/a.stage;assert not d.exists();tree=d/'tree';exports=d/'exports';tree.mkdir(parents=True);exports.mkdir()
 baseline=load(OLD/'START.json');assert len(baseline['source_before'])==201
 sources={}
 for name,pin in baseline['source_before'].items():
  raw=(R/name).read_bytes();expected=result['compiler_content_sha256'].get(name,pin)
  assert sha(raw)==expected,name
  target=tree/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);sources[name]=raw
 sources[SOURCE]=(B/'Q03OpeningAllSlow20261202.t.sol').read_bytes();(tree/SOURCE).write_bytes(sources[SOURCE])
 original=(R/'foundry.toml').read_bytes();assert original.count(b'fs_permissions = [')==1
 config=original.replace(b'fs_permissions = [',('fs_permissions = [{ access = "read-write", path = "'+exports.as_posix()+'" }, ').encode())
 # The private tree contains exact source files, not unrelated package-manager
 # manifests. Preserve the prior producer's complete effective remappings
 # explicitly instead of depending on auto-discovery in that reduced tree.
 prior_artifact=(OLD/'producer-artifact.json').read_bytes()
 assert sha(prior_artifact)=='a3ec2f18a69236994fef2f1142f428f27c7dc0b277d6c839bd00927dd176930d'
 remappings=json.loads(prior_artifact)['metadata']['settings']['remappings']
 config,count=re.subn(rb'remappings\s*=\s*\[.*?\]',('remappings = '+json.dumps(remappings)).encode(),config,flags=re.S)
 assert count==1
 (tree/'foundry.toml').write_bytes(config)
 forge=V/'foundry-v1.4.4/forge.exe';solc=V/'toolchain-0.8.26/solc.exe'
 assert sha(forge.read_bytes())=='8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101'
 assert sha(solc.read_bytes())=='537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
 env={k:v for k,v in os.environ.items()if k.upper()in('SYSTEMROOT','WINDIR','TEMP','TMP','USERPROFILE','APPDATA','LOCALAPPDATA','COMSPEC','PATHEXT')}
 env.update(PATH=str(solc.parent)+os.pathsep+'C:/Windows/System32',RAYON_NUM_THREADS='2',
  POPL_REFERENCE_EXPORT_PATH=str(exports/'setup'),POPL_GAS_PROFILE_EXPORT_ROOT=str(exports),
  FOUNDRY_GAS_LIMIT='10000000000',FOUNDRY_MEMORY_LIMIT='536870912')
 cmd=[str(forge),'test','--offline','--use',str(solc),'--root',str(tree),'--match-path',SOURCE,
  '--match-contract','^'+CONTRACT+'$','--match-test','^'+re.escape(METHOD)+'$',
  '--out',str(d/'test-out'),'--cache-path',str(d/'test-cache'),'--code-size-limit','1000000','-vv','--json']
 before={n:sha(raw)for n,raw in sources.items()}
 pool=gzip.compress(json.dumps({'sources':{n:{'content':raw.replace(b'\r\n',b'\n').decode()}for n,raw in sources.items()}},separators=(',',':')).encode(),mtime=0)
 (d/'COMPILED_INPUT_SOURCE_POOL.json.gz').write_bytes(pool)
 save(d/'START.json',{'schema':1,'normal_build':result['candidate_build_id'],'normal_stage':a.normal,
  'normal_result_sha256':a.normal_result_sha256,'normal_input_sha256':result['input_sha256'],'normal_output_sha256':result['compiler_output_sha256'],
  'method':METHOD,'source':SOURCE,'contract':CONTRACT,'command':cmd,'source_before':before,'compiled_closure_files':len(sources),
  'original_checkout_config_sha256':sha(original),'private_config_sha256':sha(config),'compiled_input_pool_sha256':sha(pool),
  'effective_remappings_copied_from_exact_original_producer':remappings,
  'unchanged_old_tests_selected':0,'contribution_cap':32000000,'padding_bps':2000,'production_approved':False})
 probe=subprocess.run([str(forge),'config','--json','--root',str(tree)],cwd=tree,env=env,capture_output=True,timeout=30)
 (d/'CONFIG_PROBE.json').write_bytes(probe.stdout);(d/'CONFIG_PROBE.stderr').write_bytes(probe.stderr)
 assert probe.returncode==0;effective=json.loads(probe.stdout)
 assert effective['gas_limit']==10000000000 and effective['memory_limit']==536870912
 assert effective['evm_version']=='cancun'and effective['via_ir']is True and effective['optimizer']is True
 assert effective['optimizer_runs']==1 and effective['optimizer_details']['yul']is False
 effective_src=Path(effective['src']);effective_src=effective_src if effective_src.is_absolute()else tree/effective_src
 assert effective_src.resolve()==tree/'src'and effective['fs_permissions'][0]['path']==exports.as_posix()
 begin=time.monotonic()
 with(d/'raw.json').open('xb')as stdout,(d/'stderr.log').open('xb')as stderr:
  process=subprocess.Popen(cmd,cwd=tree,env=env,stdout=stdout,stderr=stderr,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  save(d/'PID.json',{'owned_pid':process.pid})
  try:code=process.wait(timeout=2400)
  except subprocess.TimeoutExpired:process.kill();process.wait(timeout=15);raise
 raw=(d/'raw.json').read_bytes();parsed=json.loads(raw);methods=[]
 for host,body in parsed.items():
  for name,row in body.get('test_results',{}).items():methods.append({'id':host+':'+name,'status':row['status'],'reason':row.get('reason')})
 expected=SOURCE+':'+CONTRACT+':'+METHOD
 artifact=d/'test-out/Q03OpeningAllSlow20261202.t.sol'/('Q03OpeningAllSlow20261202Test.json')
 artifact_raw=artifact.read_bytes();(d/'producer-artifact.json').write_bytes(artifact_raw);obj=json.loads(artifact_raw)
 import sys;sys.path.insert(0,str(R))
 from zzz_ops.abi import keccak256
 metadata=obj['metadata'];assert set(metadata['sources'])==set(sources)
 assert all(row['keccak256']=='0x'+keccak256(sources[n].replace(b'\r\n',b'\n')).hex()for n,row in metadata['sources'].items())
 after={n:sha((tree/n).read_bytes())for n in sources}
 value={'schema':1,'exit_code':code,'elapsed_seconds':time.monotonic()-begin,'methods':methods,
  'raw_sha256':sha(raw),'artifact_sha256':sha(artifact_raw),'source_after':after,
  'source_bracket_stable':before==after,'compiled_source_metadata_verified':True,
  'original_checkout_config_unchanged':(R/'foundry.toml').read_bytes()==original,
  'candidate_checkout_sources_still_match':all(sha((R/n).read_bytes())==h for n,h in result['compiler_content_sha256'].items()),
  'unchanged_old_tests_executed':0,'public_requests_or_transactions':0,'production_approved':False}
 value['pass']=code==0 and methods==[{'id':expected,'status':'Success','reason':None}]and all(value[k]for k in('source_bracket_stable','original_checkout_config_unchanged','candidate_checkout_sources_still_match'))
 save(d/'EXECUTION.json',value);print(json.dumps({k:v for k,v in value.items()if k!='source_after'},sort_keys=True),flush=True)
 return 0 if value['pass']else 1
if __name__=='__main__':raise SystemExit(main())
