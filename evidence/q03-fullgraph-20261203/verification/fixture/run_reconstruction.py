"""NEW isolated fixture reconstruction; zero gas-profile requalification calls.

Replays only recorded successful envelopes;922 original timestamps plus64
explicitly NEW nondecreasing timestamp-independent admin choices. Different
headers are reported as NEW. No protocol storage setters or account grafts.
"""
import collections,copy,gzip,hashlib,importlib.util,json,os,sys,time,types
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def main():
 assert sha(B/'continuation_v2.py')=='8b63f81e65bef3f8716b2578a7136837a6ec7ff1d1e56e39b0147b160750c83b'
 assert sha(B/'guard_hash.py')=='d2d10d8163f8c043c950a358157f1170aeff043ce766a4e1be5687a44f001e9a'
 C=module(B/'continuation_v2.py','q03_reconstructed_fixture');G=module(B/'guard_hash.py','q03_reconstructed_guard');N=C.N;need=N.require
 need(sha(B/'RECONSTRUCTION_PLAN_PRIVATE.json')=='ab41ea5f6f9668d493f1071c24fe6fefcbbd75fd7838c2718b532fbeaf891972','Externally reviewed exact replay plan')
 plan=json.loads((B/'RECONSTRUCTION_PLAN_PRIVATE.json').read_bytes())
 need(sha(B/'population-002/FAILURE_STATE.json')==plan['starting_state_file_sha256'],'Exact retained166 input before node')
 ready=json.loads((B/'RECOVERY_CASE_SOURCES_READY.json').read_bytes())
 need(set(ready)=={'case_runner_v2.py','gas_financial_v2.py','rights_verifier_v2','rights_compiler','reconstruction_plan'},'Closed NEW recovery source gate')
 for name in('case_runner_v2.py','gas_financial_v2.py'):need(sha(B/name)==ready[name],'Exact reviewed NEW case tools before any reconstruction')
 rights_path=R/'evidence/q03-fullgraph-20261203/verification/verify_rights_v2.py';compiler=B/'rights-compile-001/OUTPUT.json'
 need(sha(rights_path)==ready['rights_verifier_v2']and sha(compiler)==ready['rights_compiler']and sha(B/'RECONSTRUCTION_PLAN_PRIVATE.json')==ready['reconstruction_plan'],'Actual reviewed helpers/plan exist before reconstruction')
 need(sha(B/'hybrid-001/setup-transactions.json')==plan['original_journal_sha256']and sha(B/'live-001/node/rpc-records.json.gz')==plan['original_RPC_sha256'],'Original untouched included journal and observations')
 collector=G.CodeHashCollector(B/'guard-hash-compile-001/GUARD_ARTIFACT.json',artifact_sha256='ff4421cd0f0551eafed59e061750b4790b48394e9f7e57d7980282298062bf88',root=R)
 C.Node.guard=G.derive_guard(C.N.M.Node.guard,collector)
 out=B/'reconstruction-001';f=C.Fixture(out)
 def nonzero_read(self,target,signature,*args,block='latest'):
  return N.words(self.rpc.call('eth_call',[{'from':N.SENDER,'to':self.contracts.get(target,target),'data':N.encode(signature,*args)},block]))
 f.read=types.MethodType(nonzero_read,f)
 try:
  f.restore(B/'population-002','FAILURE_STATE.json');f.node.mutate('anvil_impersonateAccount',[C.ENTRANT])
  equal_head=f.head();f.node.mutate('evm_setNextBlockTimestamp',[int(equal_head['timestamp'],16)])
  need(f.head()==equal_head,'Equal pending timestamp preflight changes no actual block/account state')
  N.save(out/'EQUAL_TIMESTAMP_PREFLIGHT.json',{'schema':1,'same_timestamp_setter_supported':True,'actual_head_unchanged':True,'no_block_mined':True,'pending_timestamp_overwritten_by_first_actual_plan_timestamp':True,'profile_tests_executed':0})
  N.save(out/'INTENT.json',{'schema':1,'kind':'fixture_recovery_only_not_additional_qualification','plan_sha256':sha(B/'RECONSTRUCTION_PLAN_PRIVATE.json'),'driver_sha256':sha(__file__),'new_owned_PID':f.node.proc.pid,'canonical_genesis':f.node.anchor,'all986_exact_original_included_envelopes_durably_committed_before_any_replay':True,'new_clock_choices64_not_original_proof':True,'profile_estimate_calls':0,'profile_simulation_calls':0,'no_account_or_storage_mutator':True,'public_transactions':0})
  observed=[];different_headers=0
  with (out/'REPLAY_RECEIPTS_PRIVATE.jsonl').open('x')as journal:
   for index,a in enumerate(plan['actions']):
    need(f.node.pending is None,'No uncertain replay can be resent')
    head=f.head();need(int(head['number'],16)+1==a['number']and a['timestamp']>=int(head['timestamp'],16),'Exact next height and never decreasing reconstructed time')
    f.node.mutate('evm_setNextBlockTimestamp',[a['timestamp']])
    if a['kind']=='empty':
     f.node.mutate('evm_mine',[]);new=f.head();need(int(new['timestamp'],16)==a['timestamp'],'Exact captured empty-block timestamp')
     row={'action_index':index,'kind':'empty','actual_header':new,'captured_original_timestamp':a['timestamp']}
    else:
     old=a['row'];tx=copy.deepcopy(old['submitted']);sender=tx['from']
     need(sender in(N.SENDER,C.ENTRANT)and tx['nonce']==f.rpc.call('eth_getTransactionCount',[sender,'latest']),'Recorded included sender/nonce exact; never guessed')
     need(int(old['receipt']['status'],16)==1 and old['transaction']['input']==tx['data']and old['transaction']['nonce']==tx['nonce']and int(old['transaction']['gas'],16)==int(tx['gas'],16),'Only original successfully included exact envelope')
     f.node.reviewed=copy.deepcopy(tx);f.node.pending='reconstruction_submission_uncertain_do_not_resend';txhash=f.node.mutate('eth_sendTransaction',[tx]);f.node.pending=txhash
     receipt=None;until=time.monotonic()+20
     while time.monotonic()<until:
      receipt=f.rpc.call('eth_getTransactionReceipt',[txhash])
      if receipt is not None:break
      time.sleep(.05)
     need(receipt is not None and int(receipt['status'],16)==1,'Successful reconstruction receipt; no resend')
     actual=f.rpc.call('eth_getTransactionByHash',[txhash]);need(actual['input']==tx['data']and actual['from'].lower()==sender and actual['to'].lower()==tx['to']and actual['nonce']==tx['nonce']and int(actual['gas'],16)==int(tx['gas'],16)and int(actual['value'],16)==int(tx['value'],16),'Exact reconstructed actual envelope')
     need(receipt['gasUsed']==old['receipt']['gasUsed'],'Actual replay gas exactly matches original included execution')
     def logs(values):return [(x['address'].lower(),tuple(x['topics']),x['data'])for x in values]
     need(logs(receipt['logs'])==logs(old['receipt']['logs']),'All original event semantics and order reproduced')
     f.node.pending=None;new=f.head();need(int(new['number'],16)==a['number']and int(new['timestamp'],16)==a['timestamp'],'Actual reconstructed height/time exact to plan')
     before=plan['known_headers'].get(str(a['number']))
     if before:need(new['stateRoot']==before['stateRoot'],'Reconstructed account root equals actual original observed state')
     different_headers+=receipt['blockHash']!=old['receipt']['blockHash']
     row={'action_index':index,'kind':'transaction','original_transaction_hash':a['original_transaction_hash'],'original_block_hash':old['receipt']['blockHash'],'timestamp_provenance':a['timestamp_provenance'],'new_admin_clock':a.get('unknown_original_timestamp',False),'actual_receipt':receipt,'actual_header':new,'exact_gas_and_all_logs_match':True}
     observed.append(row)
    journal.write(json.dumps(row,separators=(',',':'))+'\n');journal.flush()
    if len(observed)%100==0 or len(observed)==986:print(json.dumps({'stage':'fixture_reconstruction_only','included_replayed':len(observed),'total':986,'profile_tests_rerun':0,'RPC_records':len(f.node.records)}),flush=True)
   os.fsync(journal.fileno())
  original=plan['expected_original_final_header'];final=f.head()
  need(final['number']==original['number']and final['timestamp']==original['timestamp']and final['stateRoot']==original['stateRoot'],'Mandatory full account-state root/number/time equivalence')
  prefix=json.loads((B/'live-001/PREFIX_CONTEXT_PRIVATE.json').read_bytes());f.ids=prefix['ids'];f.bucket=prefix['bucket'];f.extra=prefix['extra'];f.royalty_tokens=[f.contracts['currency_'+str(i)]for i in range(64)]
  hybrid=json.loads((B/'hybrid-001/HYBRID_RESULT.json').read_bytes());f.extra['hybrid']=hybrid
  f.assert_prefix(999);need(f.read('royalties','totalWeight()')==[1499]and f.read('royalties','royaltiesOpen()')==[1],'Original999/1499 complete one-hour cohort')
  for asset in[N.ZERO]+f.royalty_tokens:
   for signature,expected in(('eligibleCount(address)',999),('eligibleWeight(address)',1499),('accounted(address)',2996),('openingPool(address)',2996),('liabilities(address)',0),('orphaned(address)',0),('allocationCursor(address)',0)):
    need(f.read('royalties',signature,asset)==[expected],'Exact all65 reconstructed pre-opening books')
   actual=int(f.rpc.call('eth_getBalance',[f.contracts['royalties'],'latest']),16)if asset==N.ZERO else N.words(f.rpc.call('eth_call',[{'from':N.SENDER,'to':asset,'data':N.encode('balanceOf(address)',f.contracts['royalties'])},'latest']))[0]
   need(actual==2996,'Actual all65 royalty receipt units exactly backed')
  for sender in(N.SENDER,C.ENTRANT):
   old_last=next(a['row']for a in reversed(plan['actions'])if a['kind']=='transaction'and a['row']['submitted']['from']==sender)
   need(int(f.rpc.call('eth_getTransactionCount',[sender,'latest']),16)==int(old_last['submitted']['nonce'],16)+1,'Canonical final sender nonce equals exact original included history')
  group=f.read('vault','group(uint256)',f.bucket);need(group[1]==hybrid['new_main']and f.read('liquidity','secondaryId(uint256)',group[1])==[hybrid['new_residual']],'Exact same main and residual association')
  for leg in hybrid['physical_positions']:
   need(f.read('position_manager','getPositionLiquidity(uint256)',leg['id'])==[int(leg['liquidity'])]and f.read('position_manager','ownerOf(uint256)',leg['id'])==[int(f.contracts['vault'],16)]and f.read('liquidity','ticks(uint256)',leg['id'])==leg['ticks_raw'],'Exact reconstructed LP liquidity/range/custody')
  last=plan['actions'][-1];need(last['label']=='exact-amount opening-ZZZ ZZZ approval','Original already confirmed approval retained')
  amount=N.words('0x'+last['row']['submitted']['data'][10:])[1];allowance=f.read('zzz','allowance(address,address)',C.ENTRANT,f.contracts['activation_entry'])[0];need(allowance==amount,'Original exact last approval preserved')
  f.extra['confirmed_reconstruction_approval']={'owner':C.ENTRANT,'spender':f.contracts['activation_entry'],'amount':str(amount),'original_receipt_row_sha256':N.sha(N.P.canonical(last['row'])),'new_reconstruction_receipt_journal_sha256':sha(out/'REPLAY_RECEIPTS_PRIVATE.jsonl'),'last_action_index':len(plan['actions'])-1}
  f.artifacts.check_sources();f.node.guard()
  N.save(out/'STATE_EQUIVALENCE.json',{'schema':1,'pass':True,'actual_replayed_transactions':986,'original_known_timestamps':922,'NEW_admin_clock_choices':64,'same_account_stateRoot':final['stateRoot'],'original_header_hash':original['hash'],'NEW_header_hash':final['hash'],'different_replayed_block_hashes':different_headers,'identical_old_header_history_claimed':False,'all65_books_balances_counters_equal':True,'same_real39_and_native_runtime_guards':True,'same_two_LP_liquidity_ranges_custody':True,'same_sender_nonces':True,'existing_exact_approval_preserved':True,'profile_tests_rerun':0,'actual_guard':collector.summary()})
  # NEW helper/source gate and smoke happen only after exact reconstruction.
  ready=json.loads((B/'RECOVERY_CASE_SOURCES_READY.json').read_bytes())
  for name in('case_runner_v2.py','gas_financial_v2.py'):need(sha(B/name)==ready[name],'Exact reviewed NEW case tools')
  rights_path=R/'evidence/q03-fullgraph-20261203/verification/verify_rights_v2.py';compiler=B/'rights-compile-001/OUTPUT.json'
  need(sha(rights_path)==ready['rights_verifier_v2']and sha(compiler)==ready['rights_compiler'],'NEW explicit caller rights helper and unchanged compiled probe')
  rights=module(rights_path,'q03_reconstructed_rights_v2');cases=module(B/'case_runner_v2.py','q03_reconstructed_cases_v2')
  # Real nonzero-caller first/last-currency smoke, then exact4NFT probe ABI.
  for asset in(f.royalty_tokens[0],f.royalty_tokens[-1]):need(N.words(f.rpc.call('eth_call',[{'from':N.SENDER,'to':asset,'data':N.encode('balanceOf(address)',f.contracts['royalties'])},'latest']))==[2996],'Actual corrected caller first/last token balance smoke')
  compiled=json.loads(compiler.read_bytes())['contracts']['RightsProbe.sol']['Q03RoyaltyRightsProbe']['evm']['bytecode']['object']
  assets=[N.ZERO]+f.royalty_tokens
  arguments=rights.word(f.contracts['nft'])+rights.word(f.contracts['royalties'])+rights.word(1)+rights.word(4)+rights.word(160)+rights.word(65)+b''.join(rights.word(x)for x in assets)
  smoke=N.words(f.rpc.call('eth_call',[{'from':N.SENDER,'data':'0x'+compiled+arguments.hex(),'gas':hex(24_000_000)},'latest']))
  need(smoke and smoke[0]==64,'Actual corrected four-NFT royalty probe ABI smoke before measured Entry')
  N.save(out/'CALLER_SMOKE.json',{'schema':1,'pass':True,'explicit_nonzero_caller':N.SENDER,'first_and_last_currency_balance':2996,'four_NFT_probe_actual_output_words':len(smoke),'profile_calls_executed':0})
  result=cases.run(f,rights,compiler)
  N.save(out/'RESULT.json',{'schema':1,'complete':len(result)==4,'all_profiles_admitted':len(result)==4 and all(v['admitted']for v in result.values()),'fixture_reconstruction_not_qualification_replay':True,'source_state_equivalence_sha256':sha(out/'STATE_EQUIVALENCE.json'),'cases':result,'guard':collector.summary(),'public_transactions':0})
 except BaseException as e:
  if out.exists()and not(out/'FAILURE.json').exists():N.save(out/'FAILURE.json',{'error_type':type(e).__name__,'message':str(e),'pending':f.node.pending if f.node else None,'no_automatic_retry':True,'no_full_RPC_state_export':True})
  raise
 finally:
  if f.node and f.node.proc:f.stage_stop(sys.exc_info()[1])
if __name__=='__main__':main()
