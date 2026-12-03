"""Finite NEW real39 continuation: missing genuine entries, hybrid, four cases.

No full-state RPC export is requested. The root-owned old166 state is retained;
all NEW receipts, traces and bounded rights matrices are recorded before each
explicit own-lab branch revert. Existing chains and services are never targets.
"""
import hashlib,importlib.util,json,math,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m

def main():
 require=lambda condition,reason:None if condition else(_ for _ in ()).throw(ValueError(reason))
 require(sha(B/'continuation_v2.py')=='8b63f81e65bef3f8716b2578a7136837a6ec7ff1d1e56e39b0147b160750c83b','Exact reviewed new continuation source')
 require(sha(B/'guard_hash.py')=='d2d10d8163f8c043c950a358157f1170aeff043ce766a4e1be5687a44f001e9a','Exact reviewed new live code-hash guard')
 require(sha(B/'rights-compile-001/OUTPUT.json')=='32030767828522c051bef853b45dd81e5e7b82c0683643a68a4f1cbf5f5e0625','Root actual rights constructor artifact exists before missing population')
 C=module(B/'continuation_v2.py','q03_live_continuation_v2');G=module(B/'guard_hash.py','q03_live_hash_guard')
 collector=G.CodeHashCollector(B/'guard-hash-compile-001/GUARD_ARTIFACT.json',artifact_sha256='ff4421cd0f0551eafed59e061750b4790b48394e9f7e57d7980282298062bf88',root=R)
 C.Node.guard=G.derive_guard(C.N.M.Node.guard,collector)
 out=B/'live-001';f=C.Fixture(out);N=C.N
 try:
  f.restore(B/'population-002','FAILURE_STATE.json')
  require(f.node.pending is None and f.read('royalties','activationCount()')==[166],'Exact no-pending genuine166 continuation')
  f.node.mutate('anvil_impersonateAccount',[C.ENTRANT])
  shares=f.extra['seeded_shares'];require(len(shares)==1000 and sum(int(v)>0 for v in shares)==166,'Prior actual SharesAdded events recovered without replay')
  counts={'ETH':0,'ZZZ':0}
  for row in json.loads((B/'population-002/setup-transactions.json').read_bytes()):
   if row['label'].startswith('configure:activation_entry:executeReviewed'):
    source=N.words('0x'+row['transaction']['input'][10:])[2];require(source in(0,int(N.P.NATIVE['zzz'],16)),'Prior exact source receipt');counts['ETH'if source==0 else'ZZZ']+=1
  f.extra['arrival_asset_counts']=counts
  N.save(out/'START.json',{'schema':1,'new_driver_sha256':sha(__file__),'new_continuation_sha256':sha(B/'continuation_v2.py'),'new_guard_sha256':sha(B/'guard_hash.py'),'source_state_sha256':sha(B/'population-002/FAILURE_STATE.json'),'source_context_sha256':sha(B/'population-002/CONTINUATION_CONTEXT.json'),'real39runtime_verification_sha256':sha(R/'evidence/q03-fullgraph-20261203/RUNTIME_VERIFICATION.json'),'actual_start_count':166,'no_prior_mint_trait_or_entry_replay':True,'maximum_RPC_records':100000,'maximum_owned_seconds':3600,'block_gas_limit':32000000,'entry_cap':32000000,'entry_padding_bps':2000,'existing_environments_targeted':False,'public_transactions':0})
  target=math.isqrt(2000*(1<<192))
  for activation in range(167,1000):
   require(len(f.node.records)<60000,'Reserve remaining100k envelope for hybrid and four-case proofs')
   ordinal=1000-activation;asset=N.P.NATIVE['zzz']if f.native_market()[0]<target else N.ZERO
   row=f.entry(ordinal,asset);C.shares_event(f,row);counts['ETH'if asset==N.ZERO else'ZZZ']+=1
   if activation%100==0 or activation==999:print(json.dumps({'stage':'real_entry_continuation','active':activation,'RPC_records':len(f.node.records),'ETH':counts['ETH'],'ZZZ':counts['ZZZ']}),flush=True)
  f.bucket=f.read('vault','nftBucket(uint256)',f.ids[0])[0];f.extra['active']=999;f.assert_prefix(999)
  require(sum(int(v)>0 for v in f.extra['seeded_shares'])==999 and f.extra['seeded_shares'][999]=='0','All999 independently event-derived seeded shares')
  N.save(out/'PREFIX_COMPLETE.json',{'schema':1,'complete':True,'actual999Entries':True,'minted':1000,'active':999,'rarity_weight':f.read('royalties','totalWeight()')[0],'arrival_asset_counts':counts,'current_header':f.head(),'guard':collector.summary(),'no_full_state_export_requested':True,'existing_chain_reset':False})
  N.save(out/'PREFIX_CONTEXT_PRIVATE.json',{'contracts':f.contracts,'runtime_pins':f.runtime_pins,'ids':f.ids,'bucket':f.bucket,'sale_end':f.sale_end,'extra':f.extra,'source_build':f.artifacts.profile,'current_header':f.head(),'owned_PID':f.node.proc.pid,'capture_only_live_context':True,'full_restore_package':False})
  # A closed source-readiness handoff lets the independent financial checker
  # finish while genuine missing entries execute. This never approves code by
  # absence: a bounded missing/changed file refuses before the next operation.
  ready=B/'CASE_SOURCES_READY.json';until=time.monotonic()+300
  while not ready.exists()and time.monotonic()<until:
   require(f.node.proc.poll()is None and f.node.pending is None,'Owned live finite fixture while waiting for reviewed tools');time.sleep(.25)
  require(ready.exists(),'Reviewed financial/rights/hybrid sources ready within five minutes')
  pins=json.loads(ready.read_bytes());require(set(pins)=={'hybrid_stage.py','case_runner.py','gas_financial.py','rights_verifier','rights_compiler'},'Closed read-only source handoff')
  for name in('hybrid_stage.py','case_runner.py','gas_financial.py'):require(sha(B/name)==pins[name],'Exact reviewed remaining tool '+name)
  rights_path=R/'evidence/q03-fullgraph-20261203/verification/verify_rights.py';rights_compiler=B/'rights-compile-001/OUTPUT.json'
  require(sha(rights_path)==pins['rights_verifier']and sha(rights_compiler)==pins['rights_compiler'],'Actual reviewed rights helper/constructor artifacts')
  hybrid=module(B/'hybrid_stage.py','q03_live_guarded_hybrid');hybrid.prepare_hybrid(f,output=B/'hybrid-001')
  print(json.dumps({'stage':'real_guarded_hybrid_created','main':f.read('vault','group(uint256)',f.bucket)[1],'RPC_records':len(f.node.records)}),flush=True)
  # Both fee currencies must be nonzero before contribution checkpoint proofs.
  f.configure('external_actor','swapExact(bool,uint256,uint160,uint256)',1,N.UNIT,4295128740,1,value=N.UNIT)
  f.configure('zzz','approve(address,uint256)',f.contracts['external_actor'],100*N.UNIT)
  f.configure('external_actor','swapExact(bool,uint256,uint160,uint256)',0,100*N.UNIT,1461446703485210103287273052203988822378723970341,1)
  f.configure('zzz','approve(address,uint256)',f.contracts['external_actor'],0)
  hybrid.publish_actual_spot(f,N)
  f.configure('vault','collectFees(uint256,uint256)',f.bucket,int(f.head()['timestamp'],16)+600)
  for asset in(N.ZERO,N.P.NATIVE['zzz']):require(f.read('rewards','liabilities(address)',asset)[0]>0 and f.read('fees','compoundBalance(uint256,address)',f.bucket,asset)[0]>0,'Both real LP reward liabilities and compound fees are funded')
  f.send('actual opening native royalty receipt','royalties','0x',value=2996)
  for i in range(64):f.configure('currency_'+str(i),'mint(address,uint256)',f.contracts['royalties'],2996)
  f.configure('royalties','syncAll()')
  require(f.read('royalties','royaltiesOpen()')==[0]and f.read('royalties','activationCount()')==[999],'Opening receipts checkpoint into actual999 cohort before deadline')
  for i in range(64):f.configure('currency_'+str(i),'slowFor(address)',f.contracts['royalties'])
  f.advance(f.sale_end+3600);hybrid.publish_actual_spot(f,N)
  require(f.read('royalties','royaltiesOpen()')==[1]and f.read('royalties','activationCount()')==[999],'Full scheduled one-hour window retained')
  cases=module(B/'case_runner.py','q03_real_cold_cases');rights=module(rights_path,'q03_all1000_exact_rights')
  result=cases.run(f,rights,rights_compiler)
  N.save(out/'RESULT.json',{'schema':1,'complete':len(result)==4,'all_profiles_admitted':len(result)==4 and all(v['admitted']for v in result.values()),'actual_source_build':f.artifacts.profile,'guard':collector.summary(),'actual_RPC_records':len(f.node.records),'existing_environments_targeted':False,'public_transactions':0,'full_state_backup_claimed':False})
 except BaseException as e:
  if out.exists()and not(out/'FAILURE.json').exists():N.save(out/'FAILURE.json',{'error_type':type(e).__name__,'message':str(e),'completed_receipts':len(f.receipts),'pending':f.node.pending if f.node else None,'no_automatic_retry':True,'complete_full_state_export_requested':False})
  raise
 finally:
  if f.node and f.node.proc:
   N.save(out/'FINAL_SOURCE_GUARD.json',collector.summary())
   # No full-state dump; finite source/receipt journals are retained. The Node
   # still stops only its authenticated child and preserves original failures.
   f.stage_stop(sys.exc_info()[1])
   if not(out/'STOP.json').exists():N.save(out/'STOP.json',{'owned_node_stopped':f.node.proc.poll()is not None,'owned_PID':f.node.proc.pid,'existing_services_targeted':False,'pending':f.node.pending})
if __name__=='__main__':main()
