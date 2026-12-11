"""NEW isolated exact-account setup recovery and gated NEW Q03 cases only."""
import ast,hashlib,importlib.util,json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
OLD=R/'cache-q03-fullgraph-20261203'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
SOURCE=OLD/'run_reconstruction.py'
EXPECTED='ed5651f8ce223629a382b896e75355a2d56ac7253a4d8a3d2e31c055b8b63fed'

def callback(f,N,out,collector):
 until=time.monotonic()+1200
 while not(B/'READY.json').exists():
  if time.monotonic()>until:raise ValueError('NEW scenario review not ready; stop owned node without case submission')
  if f.node.pending is not None:raise ValueError('Unexpected pending while awaiting review')
  time.sleep(1)
 ready=json.loads((B/'READY.json').read_bytes())
 for name,pin in ready['sources'].items():
  if sha(B/name)!=pin:raise ValueError('NEW reviewed case source pin '+name)
 if ready['adapter_sha256']!=sha(__file__):raise ValueError('NEW adapter changed')
 spec=importlib.util.spec_from_file_location('q03_new_fault_cases',B/'fault_cases.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 result=m.run(f,N,out,collector)
 N.save(out/'RESULT.json',{'schema':1,'kind':'new_fault_recovery_aged_state_cases','fixture_reconstruction_not_additional_coverage':True,'source_state_equivalence_sha256':sha(out/'STATE_EQUIVALENCE.json'),'cases':result,'guard':collector.summary(),'public_transactions':0})

def main():
 if sha(SOURCE)!=EXPECTED:raise ValueError('Exact reviewed original reconstruction source')
 original=SOURCE.read_text(encoding='utf-8')
 ast.parse(original)
 needle="out=B/'reconstruction-001';f=C.Fixture(out)"
 if original.count(needle)!=1:raise ValueError('One exact original output binding')
 revised=original.replace(needle,"N.WORK=NEWBASE;out=NEWBASE/'reconstruction-001';f=C.Fixture(out)")
 start=revised.index('  # NEW helper/source gate and smoke happen only after exact reconstruction.')
 end=revised.index(' except BaseException as e:',start)
 revised=revised[:start]+"  NEW_CALLBACK(f,N,out,collector)\n"+revised[end:]
 revised=revised.replace("if __name__=='__main__':main()",'')
 ast.parse(revised)
 ns={'__file__':str(SOURCE),'__name__':'q03_new_fault_fixture_adapter','NEWBASE':B,'NEW_CALLBACK':callback}
 exec(compile(revised,'<NEW_Q03_fault_exact_setup_adapter>','exec'),ns)
 note={'schema':1,'original_driver_sha256':EXPECTED,'new_adapter_sha256':sha(__file__),'new_compiled_body_sha256':hashlib.sha256(revised.encode()).hexdigest(),'delta':'Only NEW exclusive output namespace and post-equivalence callback; skip old helper smoke and four old qualification cases. Exact986 known-included setup recovery and all source/guard/root checks remain.','old_profile_tests_rerun':0,'existing_environments_targeted':False,'public_transactions':0}
 with(B/'ADAPTER_PLAN.json').open('x',encoding='utf-8')as h:json.dump(note,h,indent=2)
 ns['main']()
if __name__=='__main__':main()
