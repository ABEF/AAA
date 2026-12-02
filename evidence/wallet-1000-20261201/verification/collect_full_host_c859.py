"""One fixed source-only, zero-RPC stopped evidence curation section."""
import argparse,hashlib,importlib.util,json,shlex,subprocess
from pathlib import Path
B=Path(__file__).resolve().parent;ROOT=B.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser();p.add_argument('section',choices=('summary','cards-a','cards-b'));a=p.parse_args()
T=ROOT/'reports/ubuntu-keeper-20261121/transport/strict_transport.py'
assert sha(T.read_bytes())=='a7f7f91863833bca9081b0ad6af833a1cf5147e65f1c2cfe7e058449f1bddc45'
source=(B/'collect_full_c859.py').read_bytes()
assert len(source)==14713 and sha(source)=='4dcfbeb695485bcf798f8b2fdd229220bb904190149f3718acd62346e0cfdf32'
compile(source,'<closed_stopped_full_curation>','exec')
boot='''import hashlib,sys
sys.dont_write_bytecode=True
n=int.from_bytes(sys.stdin.buffer.read(4),'big');assert 0<n<=32768
b=sys.stdin.buffer.read(n);assert len(b)==n and hashlib.sha256(b).hexdigest()==sys.argv[1]
sys.argv=[sys.argv[0],sys.argv[2]]
exec(compile(b,'<closed_stopped_full_curation>','exec'),{'__name__':'__main__'})
'''
spec=importlib.util.spec_from_file_location('full_curation_strict_transport',T)
transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
out=B/('c859-final-'+a.section+'-001');assert not out.exists();out.mkdir()
command='python3 -B -c '+shlex.quote(boot)+' '+sha(source)+' '+shlex.quote(a.section)
process=subprocess.run([*transport.ssh(),command],input=len(source).to_bytes(4,'big')+source,
    stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45)
assert len(process.stdout)+len(process.stderr)<=65536
(out/'stdout.json').write_bytes(process.stdout);(out/'stderr.raw').write_bytes(process.stderr)
record={'schema':1,'section':a.section,'exit_code':process.returncode,'public_source_sha256':sha(source),
 'public_source_bytes':len(source),'stdout_sha256':sha(process.stdout),'stderr_sha256':sha(process.stderr),
 'RPC_calls':0,'remote_files_written':0,'raw_operational_data_uploaded':False}
if process.returncode==0:
 value=json.loads(process.stdout);assert value['complete']is True and value['section']==a.section
(out/'EXECUTION.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
print(json.dumps(record,sort_keys=True));raise SystemExit(process.returncode)
