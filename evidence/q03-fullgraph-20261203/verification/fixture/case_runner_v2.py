"""NEW isolated real39 four-case cold profile/rights runner; no old suites."""
import copy,hashlib,importlib.util,json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def run_case(f,kind,growth,rights_module,rights_compiler):
 N=sys.modules[f.__class__.__module__].N
 financial=module(B/'gas_financial_v2.py','q03_new_financial_checks')
 name=('growth'if growth else'opening')+'-'+kind
 output=B/'cases-recovery-001'/name;output.mkdir(parents=True,exist_ok=False)
 require=N.require;save=N.save
 require(f.node.pending is None,'No pending transaction before isolated case')
 identifier=f.ids[999];asset=N.ZERO if kind=='ETH'else N.P.NATIVE['zzz']
 quoted_price=f.read('oracle','priceBounds(address)',asset);digits=f.read('oracle','tokenDecimals(address)',asset)[0]
 require(len(quoted_price)==3 and 0<quoted_price[0]<=quoted_price[1]and digits==18,'Actual fixed principal decimal and price bounds')
 amount=(110*N.UNIT*10**digits+quoted_price[0]-1)//quoted_price[0]
 source_usd=amount*quoted_price[0]//10**digits
 require(source_usd>=110*N.UNIT,'Rounded source input covers the same110USD workload')
 require(f.read('nft','ownerOf(uint256)',identifier)==[int(sys.modules[f.__class__.__module__].ENTRANT,16)],'Current actual entrant owner')
 entrant=sys.modules[f.__class__.__module__].ENTRANT
 require(f.rpc.call('eth_getCode',[entrant,'latest'])=='0x','Measured caller is the actual empty-code entrant EOA')
 require(f.read('nft','tokenAtOrdinal(uint256)',1000)==[identifier]and f.read('nft','rarityOf(uint256)',identifier)==[0]and f.read('nft','traitsReady(uint256)',identifier)==[1],'Actual ordered finalized Common entrant')
 require(f.read('royalties','ACTIVATION_WINDOW()')==[3600]and f.read('royalties','royaltiesOpen()')==[1]and int(f.head()['timestamp'],16)>=f.read('royalties','royaltiesOpenAt()')[0],'Unchanged complete one-hour royalty opening window')
 allowance_before=f.read('zzz','allowance(address,address)',entrant,f.contracts['activation_entry'])[0]
 approval_reused=False
 if kind=='ZZZ'and allowance_before==amount:
  approval=f.extra.get('confirmed_reconstruction_approval',{})
  require(approval.get('owner')==entrant and approval.get('spender')==f.contracts['activation_entry']and approval.get('amount')==str(amount),'Existing exact approval has authenticated reconstruction receipt provenance')
  approval_reused=True
 elif kind=='ZZZ':
  require(allowance_before==0,'Unexpected source allowance refuses without resetting it')
  f.send_as(entrant,'exact-amount '+name+' ZZZ approval','zzz',N.encode('approve(address,uint256)',f.contracts['activation_entry'],amount),cap=32_000_000,padding=2000)
  require(f.read('zzz','allowance(address,address)',entrant,f.contracts['activation_entry'])==[amount],'Exact reviewed source allowance')
 f.node.guard();anchor=f.head();number=anchor['number'];fingerprint=f.read('protocol_policy','entryFingerprint()')[0]
 require(f.read('oracle','priceBounds(address)',asset)==quoted_price,'Inputs remain exact after actual source approval')
 payload=N.encode('executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)',identifier,N.POOL,asset,amount,1,int(anchor['timestamp'],16)+600,int(growth),300,fingerprint)
 tx={'from':entrant,'to':f.contracts['activation_entry'],'data':payload,'value':hex(amount if kind=='ETH'else 0),'gas':hex(32_000_000)}
 nonce=f.rpc.call('eth_getTransactionCount',[entrant,number]);actual_nonce_latest=f.rpc.call('eth_getTransactionCount',[entrant,'latest']);require(nonce==actual_nonce_latest,'Fresh exact nonce unchanged')
 case={'label':name,'growth':growth,'opening':not growth,'kind':kind,'nft_id':identifier,'sender':entrant,'data':payload,'value':int(tx['value'],16),'destination':tx['to'],'shared_bucket':f.bucket,'pins':dict(f.contracts),'anchor':anchor}
 prestate=financial.capture(f,case)
 save(output/'PRESTATE_PRIVATE.json',prestate)
 save(output/'START.json',{'schema':1,'normal_build':f.artifacts.profile,'normal_files':f.artifacts.file_pins,'normal_sources':f.artifacts.source_pins,'case':name,'cold_anchor':anchor,'caller':entrant,'source_asset':asset,'source_amount':str(amount),'source_decimals':digits,'source_lower_price_usd18':str(quoted_price[0]),'source_upper_price_usd18':str(quoted_price[1]),'source_gross_lower_usd18':str(source_usd),'gas_cap':32_000_000,'padding_bps':2000,'exact_ZZZ_approval_separate':kind=='ZZZ'and not approval_reused,'confirmed_exact_ZZZ_approval_reused':approval_reused,'prior_ZZZ_allowance':str(allowance_before),'old_suites_executed':0,'public_transactions':0,'case_runner_sha256':sha(Path(__file__)),'financial_checker_sha256':sha(B/'gas_financial_v2.py')})
 def attempt(method,params):
  try:return {'ok':True,'result':f.rpc.call(method,params)}
  except N.LocalRPCError as e:return {'ok':False,'error':e.error}
 call=attempt('eth_call',[tx,number]);estimate=attempt('eth_estimateGas',[tx,number]);estimated=int(estimate['result'],16)if estimate['ok']else None
 padded=(estimated*120+99)//100 if estimated is not None else None
 result={'schema':1,'case':name,'normal_build':f.artifacts.profile,'cold_anchor_number':int(number,16),'cold_anchor_hash':anchor['hash'],'cold32M_call':call,'cold32M_estimate':estimate,'estimated_gas':estimated,'padded_gas':padded,'cap':32_000_000,'padding_bps':2000,'exact_amount_source_approval':kind=='ZZZ','confirmed_existing_approval_reused':approval_reused,'prior_unrelated_ZZZ_allowance':str(allowance_before),'admitted':False,'actual_receipt_committed':False,'rights_checked':False,'production_approved':False,'public_transactions':0}
 if not(call['ok']and call['result']=='0x'and estimated is not None and 21000<=estimated<=padded<=32_000_000):
  save(output/'RESULT.json',result);print(json.dumps({'stage':'cold_case_profile_refusal','case':name,'estimated_gas':estimated,'padded_gas':padded}),flush=True);return result
 tx['gas']=hex(padded);exact=attempt('eth_call',[tx,number]);result['exact_padded_call']=exact
 if not(exact['ok']and exact['result']=='0x'):
  save(output/'RESULT.json',result);return result
 trace=f.rpc.call('debug_traceCall',[tx,number,{'tracer':'callTracer','tracerConfig':{'withLog':True},'timeout':'45s'}])
 require(not trace.get('error'),'Exact padded trace succeeds')
 import gzip
 raw=N.P.canonical(trace)
 with gzip.open(output/'TRACE_PRIVATE.json.gz','xb')as handle:handle.write(raw)
 require(f.head()['hash']==anchor['hash'] and f.rpc.call('eth_getTransactionCount',[entrant,'latest'])==nonce,'Captured cold state and nonce remain unchanged')
 submitted={**tx,'nonce':nonce,'gasPrice':f.rpc.call('eth_gasPrice')};save(output/'INTENT.json',{'exact_submitted':submitted,'estimate':estimated,'padded_gas':padded,'cap':32_000_000,'padding_bps':2000,'exact_nonreverting_padded_trace_sha256':sha(output/'TRACE_PRIVATE.json.gz'),'no_automatic_resend':True})
 f.node.reviewed=copy.deepcopy(submitted);f.node.pending='submission_uncertain_do_not_resend';txhash=f.node.mutate('eth_sendTransaction',[submitted]);f.node.pending=txhash
 receipt=None;until=time.monotonic()+20
 while time.monotonic()<until:
  receipt=f.rpc.call('eth_getTransactionReceipt',[txhash])
  if receipt is not None:break
  time.sleep(.05)
 require(receipt is not None and int(receipt['status'],16)==1,'Actual successful included case receipt required; never resend')
 included=f.rpc.call('eth_getTransactionByHash',[txhash]);require(included['input']==payload and included['from'].lower()==entrant and included['to'].lower()==tx['to']and included['nonce']==nonce and int(included['gas'],16)==padded and int(included['value'],16)==case['value'],'Exact admitted included envelope')
 f.node.pending=None;require(int(receipt['gasUsed'],16)<=padded,'Actual execution stays within admitted gas envelope')
 save(output/'RECEIPT_PRIVATE.json',{'receipt':receipt,'included':included})
 proof=financial.verify(f,case,{'submitted':submitted,'estimate':estimated,'padded_gas':padded,'padding_bps':2000,'cap':32000000,'receipt':receipt,'transaction':included},trace,prestate)
 save(output/'FINANCIAL_VERIFICATION.json',proof)
 require(proof['verified'],'Exact padded financial checks complete')
 topic='0x'+N.keccak256(b'SharesAdded(uint256,uint256,uint256,uint256)').hex()
 logs=[v for v in receipt['logs']if v['address'].lower()==f.contracts['vault']and v['topics'][0]==topic]
 require(len(logs)==1 and int(logs[0]['topics'][1],16)==identifier,'Actual entrant issuance event')
 minted=N.words(logs[0]['data'])[0];expected=[int(v)for v in f.extra['seeded_shares']];expected[999]+=minted
 require(f.read('vault','sharesOf(uint256)',identifier)==[expected[999]],'Actual issued entrant shares equal event-based expectation')
 require(f.read('zzz','allowance(address,address)',entrant,f.contracts['activation_entry'])==[0 if kind=='ZZZ'else allowance_before],'ZZZ consumes exact approval; ETH preserves unrelated existing approval')
 require(f.read('zzz','allowance(address,address)',f.contracts['activation_entry'],f.contracts['vault'])==[0],'Entry to Vault approval cleared')
 rights=rights_module.collect(f,rights_compiler,incumbent=N.SENDER,entrant=entrant,expected_shares={i+1:v for i,v in enumerate(expected)},receipt_units=2996,initial_cursor=0)
 save(output/'RIGHTS_VERIFICATION.json',rights)
 f.node.guard();result.update(admitted=True,actual_receipt_committed=True,rights_checked=True,actual_receipt_gas=int(receipt['gasUsed'],16),transaction_hash=txhash,trace_gas_distinct_from_estimate=int(trace['gasUsed'],16),trace_private_sha256=sha(output/'TRACE_PRIVATE.json.gz'),financial_verification_sha256=sha(output/'FINANCIAL_VERIFICATION.json'),rights_verification_sha256=sha(output/'RIGHTS_VERIFICATION.json'),post_anchor=f.head())
 save(output/'RESULT.json',result);print(json.dumps({'stage':'cold_case_actual_pass','case':name,'estimated_gas':estimated,'padded_gas':padded,'receipt_gas':result['actual_receipt_gas'],'all1000_rights':True}),flush=True)
 return result,expected

def run(f,rights_module,rights_compiler):
 N=sys.modules[f.__class__.__module__].N;require=N.require;save=N.save
 require(f.node.pending is None,'No pending setup before controlled isolated branches')
 initial=f.node.mutate('evm_snapshot',[]);initial_header=f.head()
 outcomes={}
 zzz=run_case(f,'ZZZ',False,rights_module,rights_compiler);outcomes['opening-ZZZ']=zzz[0]if isinstance(zzz,tuple)else zzz
 require(f.node.pending is None,'All ZZZ branch receipts/proofs archived before revert')
 require(f.node.mutate('evm_revert',[initial])is True,'Owned fixture-only branch restored')
 require(f.head()['hash']==initial_header['hash'],'Exact original999 branch restored')
 f.node.mutate('evm_mine',[])
 eth=run_case(f,'ETH',False,rights_module,rights_compiler);outcomes['opening-ETH']=eth[0]if isinstance(eth,tuple)else eth
 if not isinstance(eth,tuple):
  save(B/'cases-recovery-001/RESULT.json',{'complete':False,'reason':'ETH opening profile did not admit genuine1000 growth prestate','outcomes':outcomes,'no_limit_increase':True});return outcomes
 f.extra['seeded_shares']=[str(v)for v in eth[1]]
 growth_snapshot=f.node.mutate('evm_snapshot',[]);growth_header=f.head()
 ethgrow=run_case(f,'ETH',True,rights_module,rights_compiler);outcomes['growth-ETH']=ethgrow[0]if isinstance(ethgrow,tuple)else ethgrow
 require(f.node.pending is None,'All ETH growth branch receipts/proofs archived before revert')
 require(f.node.mutate('evm_revert',[growth_snapshot])is True and f.head()['hash']==growth_header['hash'],'Exact original1000 growth branch restored')
 f.node.mutate('evm_mine',[])
 zzzgrow=run_case(f,'ZZZ',True,rights_module,rights_compiler);outcomes['growth-ZZZ']=zzzgrow[0]if isinstance(zzzgrow,tuple)else zzzgrow
 save(B/'cases-recovery-001/RESULT.json',{'complete':len(outcomes)==4,'all_profiles_admitted':all(v['admitted']for v in outcomes.values()),'outcomes':outcomes,'independent_branch_reverts_only':True,'no_existing_chain_touched':True,'no_limit_increase':True});return outcomes
