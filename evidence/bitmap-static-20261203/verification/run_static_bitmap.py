"""One offline source-bound Slither scan from the admitted bitmap compiler AST."""
from pathlib import Path
import collections,datetime,gzip,hashlib,json,os,subprocess,time
R=Path(__file__).resolve().parents[1];E=Path(__file__).resolve().parent;D=E/'run-001'
V=Path('C:/Users/Ali/.codex/visualizations/2026/10/14/01a13899-2be7-76f2-a5d0-72e4804c67b9')
B=R/'evidence/activation-q03-20261202/build'
TOOLS={
 'production-readiness-20261014/slither-venv/Scripts/python.exe':'82264b3fe4248d1ff3564a0296cbb4a266ef968799bd85902ab5eaaf3e17eb62',
 'production-readiness-20261014/slither-venv/Scripts/slither.exe':'e5a05e26bc7bd46a48b8d2e205e20a59025371e616d0e35da1ba15b02f4924ce',
 'production-readiness-20261014/slither-venv/Scripts/crytic-compile.exe':'2fb30b83d5acfd217a9e8fe14d4747a6214bbd4f5b5e47f44c1fceafe3fbe2ca',
 'foundry-v1.4.4/forge.exe':'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101',
 'toolchain-0.8.26/solc.exe':'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'}
BUILD_PINS={'compiler-input.json.gz':'5937ca7e8b735d983ee70af06676675536ce6be016437af30a7459707a105189',
 'compiler-output.json.gz':'7c2da047f9dd67cd9aaa08439b46062412cba2e283a2b51f47d2b6facefc1ebf',
 'normal-size-evidence.json':'a662db79f6bfcb600e3e200dbf216915e5a5709e7ad14b34901178f76cf4ce69',
 'START.json':'8f94c7e1fbc99d666e060c0c440067bc1de6d8fff0448c32783637b9fedb4173'}
FOUNDRY=V/'production-readiness-20261014/slither-venv/Lib/site-packages/crytic_compile/platform/foundry.py'
FOUNDRY_PIN='931faae3a50bf522cfab8c2ac0b636d7d79d62997101ef5f27253ea52c4e03c3'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):
 with p.open('x',encoding='utf8',newline='\n')as handle:json.dump(value,handle,indent=2,sort_keys=True);handle.write('\n')
assert not D.exists()
assert all(sha(V/n)==h for n,h in TOOLS.items())and sha(FOUNDRY)==FOUNDRY_PIN
assert all(sha(B/n)==h for n,h in BUILD_PINS.items())
build=json.loads((B/'normal-size-evidence.json').read_bytes())
assert build['pass']is True and build['all_pass']is True and build['candidate_build_id']=='activation-bitmap-20261202'
assert build['phase']=='admitted_without_recompilation'and len(build['gates'])==48
inp=json.loads(gzip.decompress((B/'compiler-input.json.gz').read_bytes()))
out=json.loads(gzip.decompress((B/'compiler-output.json.gz').read_bytes()))
assert len(inp['sources'])==len(out['sources'])==100
expected={**build['source_sha256'],**build['dependency_source_sha256']}
assert len(build['source_sha256'])==61 and len(build['dependency_source_sha256'])==39 and set(expected)==set(inp['sources'])
assert all(sha(R/n)==h for n,h in expected.items())
assert all((R/n).read_bytes()==row['content'].encode()for n,row in inp['sources'].items())
assert all(row.get('ast',{}).get('nodeType')=='SourceUnit'for row in out['sources'].values())
controls=('foundry.toml','package-lock.json','slither.config.json','requirements-slither.lock',
 'scripts/verify-slither.sh','scripts/check-slither-review.py')
tracked=sorted(set(expected)|set(controls));before={n:sha(R/n)for n in tracked}
D.mkdir();(D/'out').mkdir();(D/'build-info').mkdir()
bid=build['compiler_input_sha256'][:16]
info={'id':bid,'source_id_to_path':{str(x['id']):p for p,x in out['sources'].items()},'language':'Solidity',
 '_format':'ethers-rs-sol-build-info-1','input':inp,'output':out,'solcVersion':'0.8.26','solcLongVersion':'0.8.26'}
assert len(info['source_id_to_path'])==100
bi=D/'build-info'/(bid+'.json');bi.write_text(json.dumps(info,separators=(',',':')),encoding='utf8')
python=V/'production-readiness-20261014/slither-venv/Scripts/python.exe';forge=V/'foundry-v1.4.4/forge.exe'
keep=('SystemRoot','WINDIR','SystemDrive','COMSPEC','PATHEXT','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','PROGRAMDATA','HOMEDRIVE','HOMEPATH')
env={k:os.environ[k]for k in keep if k in os.environ}
env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONPYCACHEPREFIX=str(D/'unused-pycache'),FOUNDRY_OFFLINE='true')
env['PATH']=str(forge.parent)+os.pathsep+str(V/'toolchain-0.8.26')+os.pathsep+'C:/Windows/System32'
versions=subprocess.run([str(python),'-B','-X','utf8','-c',"import importlib.metadata as m; print(m.version('slither-analyzer'));print(m.version('crytic-compile'))"],env=env,capture_output=True,check=True,timeout=15)
assert versions.stdout.decode().splitlines()==['0.11.6','0.4.2'];(D/'versions.txt').write_bytes(versions.stdout)
cmd=[str(python),'-B','-X','utf8','-m','slither','.',
 '--foundry-ignore-compile','--foundry-out-directory',str(D/'out'),
 '--foundry-build-info-directory',str(D/'build-info'),'--config-file',str(R/'slither.config.json'),
 '--json',str(D/'slither.json'),'--json-types','detectors,compilations','--disable-color']
record={'schema':1,'kind':'new_current_bitmap_offline_Slither_scan_from_admitted_normal_compiler_AST',
 'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':cmd,
 'driver_sha256':sha(Path(__file__)),'build_profile':'activation-bitmap-20261202','normal_bundle_pins':BUILD_PINS,
 'exact_compiler_source_count':100,'project_sources':61,'dependency_sources':39,'source_before':before,
 'compiler_input_sha256':build['compiler_input_sha256'],'compiler_output_sha256':build['compiler_output_sha256'],
 'build_info_sha256':sha(bi),'tool_pins':TOOLS,'crytic_foundry_source_sha256':FOUNDRY_PIN,
 'ignorecompile_branch_reviewed_to_skip_build_and_clean':True,
 'compiler_reinvocation_requested':False,'process_monitoring_used_to_count_compilers':False,
 'credentials_inherited':False,'normal_limits_relaxed':False,'tests_EVM_RPC_network_or_services_requested':False,
 'production_approved':False}
write(D/'START.json',record)
begin=time.monotonic()
with(D/'slither.log').open('xb')as log:
 process=subprocess.Popen(cmd,cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 write(D/'PID.json',{'owned_pid':process.pid})
 try:code=process.wait(timeout=300)
 except subprocess.TimeoutExpired:
  process.kill();process.wait(timeout=15);write(D/'TIMEOUT.json',{'owned_pid':process.pid,'timeout_seconds':300,'pass':False});raise
raw=json.loads((D/'slither.json').read_bytes());findings=raw.get('results',{}).get('detectors',[])
write(D/'detectors-only.json',{'success':raw.get('success'),'error':raw.get('error'),'results':{'detectors':findings}})
after={n:sha(R/n)for n in tracked};stable_tools=all(sha(V/n)==h for n,h in TOOLS.items())and sha(FOUNDRY)==FOUNDRY_PIN
record.update(analyzer_exit_code=code,elapsed_seconds=round(time.monotonic()-begin,3),
 finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_after=after,
 source_unchanged=before==after,build_bundle_unchanged=all(sha(B/n)==h for n,h in BUILD_PINS.items()),tool_sources_unchanged=stable_tools,
 analyzer_success=raw.get('success'),analyzer_error=raw.get('error'),detector_count=len(findings),
 by_detector=dict(collections.Counter(x['check']for x in findings)),by_impact=dict(collections.Counter(x['impact']for x in findings)),
 raw_report_sha256=sha(D/'slither.json'),detectors_only_sha256=sha(D/'detectors-only.json'),raw_log_sha256=sha(D/'slither.log'))
record['scan_complete']=all(record[k]for k in('source_unchanged','build_bundle_unchanged','tool_sources_unchanged','analyzer_success'))
write(D/'EXECUTION.json',record)
print(json.dumps({k:record[k]for k in('scan_complete','source_unchanged','analyzer_success','analyzer_exit_code','elapsed_seconds','detector_count','by_detector','by_impact','raw_report_sha256','detectors_only_sha256')},sort_keys=True),flush=True)
raise SystemExit(0 if record['scan_complete']else 1)
