"""NEW five-case real-graph Q03 fault/recovery and organically aged workload.

No existing chain/site/service; no protocol storage writes or old gas-case rerun.
Every measured Entry uses actual fresh32M/full20% admission, padded trace and
included receipt. Claims use12M/full20%, sync uses24M/full25% unchanged.
"""
import copy,gzip,hashlib,importlib.util,json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
T=module(B/'ticket_model.py','q03_new_ticket_model');C=module(B/'fault_checks.py','q03_new_fault_checks')
require=T.require

def clean(value,folder,N):
 if isinstance(value,T.TicketModel):
  state=copy.deepcopy(value.__dict__);state['faults']=sorted(state['faults']);raw=N.P.canonical(state);pin=N.sha(raw);p=folder/('MODEL_'+pin+'_PRIVATE.json')
  if not p.exists():N.save(p,state)
  return {'independent_model_source_sha256':sha(B/'ticket_model.py'),'exact_model_state_sha256':pin,'private_model_artifact':p.name,'serialization_does_not_replace_in_memory_assertions':True}
 if isinstance(value,dict):return {k:clean(v,folder,N)for k,v in value.items()}
 if isinstance(value,list):return [clean(v,folder,N)for v in value]
 if isinstance(value,tuple):return [clean(v,folder,N)for v in value]
 return value

def save(N,path,value):return N.save(path,clean(value,path.parent,N))

def set_fault(f,N,model,assets,enabled):
 for asset in assets:
  f.configure(asset,'failFor(address)',f.contracts['royalties']if enabled else N.ZERO)
  if enabled:model.faults.add(asset)
  else:model.faults.remove(asset)

def receipt(f,N,model,asset,amount,label):
 if asset==N.ZERO:f.send('native royalty receipt '+label,'royalties','0x',value=amount,cap=24000000,padding=2500)
 else:
  f.configure(asset,'mint(address,uint256)',N.SENDER,amount,cap=24000000,padding=2500)
  f.configure(asset,'transfer(address,uint256)',f.contracts['royalties'],amount,cap=24000000,padding=2500)
 model.receipt(asset,amount)

def sync(f,N,model,asset):
 row=f.configure('royalties','sync(address)',asset,cap=24000000,padding=2500);expected=model.sync(asset)
 C.books(f,model,only_assets=[asset])
 return {'transaction':row['receipt']['transactionHash'],'estimate':row['estimate'],'padded_gas':row['padded_gas'],'expected':expected}

def refresh(f,N,days):
 old=f.head();now=int(old['timestamp'],16)+days*86400;f.advance(now)
 # Preserve exact observed price values; refresh only four explicitly controlled
 # publication times. This is correlated fixture pricing, not independent feeds.
 for role,asset in(('eth',N.ZERO),('zzz',f.contracts['zzz'])):
  # The fixture feed's actual latestRoundData answer retains the reviewed mark.
  for suffix in('a','b'):
   feed=role+'_feed_'+suffix;price=f.read(feed,'latestRoundData()')[1]
   require(0<price<10**30,'Existing finite controlled publication')
   t=int(f.head()['timestamp'],16);f.configure(feed,'set(int256,uint256,uint256)',price,t,t)
 require(int(f.head()['timestamp'],16)>=int(old['timestamp'],16)+days*86400,'Real forward local clock interval')


def claim(f,N,model,asset,ordinal):
 identifier=f.ids[ordinal-1];owner=model.owners[ordinal];expected=model.projected(asset)[ordinal]
 require(f.read('royalties','claimable(uint256,address)',identifier,asset)==[expected],'Exact modeled payable before actual owner claim')
 before=int(f.rpc.call('eth_getBalance',[owner,'latest']),16)if asset==N.ZERO else f.read(asset,'balanceOf(address)',owner)[0]
 row=f.send_as(owner,'actual royalty claim NFT'+str(ordinal),'royalties',N.encode('claim(uint256,address)',identifier,asset),cap=12000000,padding=2000)
 after=int(f.rpc.call('eth_getBalance',[owner,'latest']),16)if asset==N.ZERO else f.read(asset,'balanceOf(address)',owner)[0]
 gas=int(row['receipt']['gasUsed'],16)*int(row['receipt']['effectiveGasPrice'],16)
 require(after-before==(expected-gas if asset==N.ZERO else expected),'Actual current owner payout delta with gas separate')
 actual=model.claim(asset,ordinal);require(actual==expected,'Actual payout model matches fresh pending settlement')
 tag='0x'+N.keccak256(b'Claimed(uint256,address,address,uint256)').hex();events=[x for x in row['receipt']['logs']if x['address'].lower()==f.contracts['royalties']and x['topics'][0]==tag]
 require(len(events)==1 and int(events[0]['topics'][1],16)==identifier and int(events[0]['topics'][2],16)==int(asset,16)and int(events[0]['topics'][3],16)==int(owner,16)and N.words(events[0]['data'])==[expected],'Actual claimed event binds NFT/currency/current owner/exact units')
 C.books(f,model,only_assets=[asset])
 return {'ordinal':ordinal,'asset':asset,'owner':owner,'amount':str(expected),'transaction_hash':row['receipt']['transactionHash'],'estimate':row['estimate'],'padded_gas':row['padded_gas'],'cap':12000000,'padding_bps':2000,'exact_actual_balance_delta':True,'native_gas_separate':asset==N.ZERO}

def move(f,N,model,ordinal):
 identifier=f.ids[ordinal-1];old=model.owners[ordinal];new=model.entrant if old==model.incumbent else model.incumbent
 row=f.send_as(old,'actual NFT ownership transfer '+str(ordinal),'nft',N.encode('transferFrom(address,address,uint256)',old,new,identifier),cap=24000000,padding=2500)
 model.owners[ordinal]=new;require(f.read('nft','ownerOf(uint256)',identifier)==[int(new,16)],'Actual transferable current-owner rights')
 anchor=f.head();nonce=f.rpc.call('eth_getTransactionCount',[old,'latest']);data=N.encode('claim(uint256,address)',identifier,model.assets[1])
 try:f.rpc.call('eth_call',[{'from':old,'to':f.contracts['royalties'],'data':data,'gas':hex(12000000)},'latest'])
 except N.LocalRPCError as error:
  require('0x'+N.keccak256(b'Unauthorized()')[:4].hex()in json.dumps(error.error),'Old owner rejected specifically by authorization')
 else:raise ValueError('Previous owner cannot claim attached rights after transfer')
 require(f.head()==anchor and f.rpc.call('eth_getTransactionCount',[old,'latest'])==nonce,'Rejected old-owner simulation changes no state/nonce')
 return {'ordinal':ordinal,'old_owner':old,'new_owner':new,'transfer':row['receipt']['transactionHash'],'old_owner_claim_refused_before_submission':True}


def profile(f,N,model,expected_shares,label,kind,growth,prepared=None):
 f.artifacts.check_sources()
 folder=B/'cases'/label;folder.mkdir(parents=True,exist_ok=False)
 entrant=model.entrant;identifier=f.ids[999];asset=N.ZERO if kind=='ETH'else f.contracts['zzz']
 bounds=f.read('oracle','priceBounds(address)',asset);digits=f.read('oracle','tokenDecimals(address)',asset)[0]
 require(digits==18 and len(bounds)==3 and 0<bounds[0]<=bounds[1],'Actual principal decimals/fresh price bounds')
 amount=(110*N.UNIT*10**digits+bounds[0]-1)//bounds[0];policy=f.read('protocol_policy','entryFingerprint()')[0]
 allowance=f.read('zzz','allowance(address,address)',entrant,f.contracts['activation_entry'])[0]
 if kind=='ZZZ':
  if allowance!=amount:
   require(allowance==0,'Never clear or overwrite confirmed unrelated source approval')
   f.send_as(entrant,'exact-amount '+label+' approval','zzz',N.encode('approve(address,uint256)',f.contracts['activation_entry'],amount),cap=24000000,padding=2500)
  require(f.read('zzz','allowance(address,address)',entrant,f.contracts['activation_entry'])==[amount],'Exact token amount grant only')
 anchor=f.head();payload=N.encode('executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)',identifier,N.POOL,asset,amount,1,int(anchor['timestamp'],16)+600,int(growth),300,policy)
 if prepared is not None:
  require(prepared['asset']==asset and prepared['amount']==amount and prepared['policy']==policy,'Preparation inputs unchanged by royalty receipt arrivals')
 case={'label':label,'growth':growth,'opening':not growth,'kind':kind,'nft_id':identifier,'sender':entrant,'data':payload,'value':amount if kind=='ETH'else 0,'destination':f.contracts['activation_entry'],'shared_bucket':f.bucket,'pins':dict(f.contracts),'anchor':anchor}
 require(f.read('access','paused()')==[0]and f.read('migration_budget','emergencyActive()')==[0],'No bypass/paused emergency')
 pre=C.capture(f,case,model);save(N,folder/'PRESTATE_PRIVATE.json',pre)
 tx={'from':entrant,'to':case['destination'],'data':payload,'value':hex(case['value']),'gas':hex(32000000)}
 nonce=f.rpc.call('eth_getTransactionCount',[entrant,anchor['number']]);require(nonce==f.rpc.call('eth_getTransactionCount',[entrant,'latest']),'Fresh exact existing sender nonce')
 require(f.rpc.call('eth_call',[tx,anchor['number']])=='0x','New exact cold32M simulation')
 estimate=int(f.rpc.call('eth_estimateGas',[tx,anchor['number']]),16);padded=(estimate*120+99)//100
 require(padded<=32000000,'New full20% padded gas refuses unchanged32M')
 tx['gas']=hex(padded);require(f.rpc.call('eth_call',[tx,anchor['number']])=='0x','New exact padded simulation')
 trace=f.rpc.call('debug_traceCall',[tx,anchor['number'],{'tracer':'callTracer','tracerConfig':{'withLog':True},'timeout':'45s'}]);require(not trace.get('error'),'New exact padded financial trace')
 with gzip.open(folder/'TRACE_PRIVATE.json.gz','xb')as handle:handle.write(N.P.canonical(trace))
 submitted={**tx,'nonce':nonce,'gasPrice':f.rpc.call('eth_gasPrice')}
 N.save(folder/'INTENT.json',{'exact_submitted':submitted,'estimate':estimate,'padded_gas':padded,'cap':32000000,'padding_bps':2000,'trace_sha256':sha(folder/'TRACE_PRIVATE.json.gz'),'no_automatic_resend':True})
 require(f.head()==anchor and f.rpc.call('eth_getTransactionCount',[entrant,'latest'])==nonce,'Exact reviewed prestate/nonce remain unchanged')
 f.node.reviewed=copy.deepcopy(submitted);f.node.pending='submission_uncertain_do_not_resend';txhash=f.node.mutate('eth_sendTransaction',[submitted]);f.node.pending=txhash
 until=time.monotonic()+20;receipt=None
 while time.monotonic()<until:
  receipt=f.rpc.call('eth_getTransactionReceipt',[txhash])
  if receipt is not None:break
  time.sleep(.05)
 require(receipt is not None and int(receipt['status'],16)==1,'Actual successful included NEWcase; never resend')
 actual=f.rpc.call('eth_getTransactionByHash',[txhash]);require(actual['input']==payload and actual['from'].lower()==entrant and actual['to'].lower()==case['destination']and actual['nonce']==nonce and int(actual['gas'],16)==padded and int(actual['value'],16)==case['value'],'Exact actual included envelope')
 f.node.pending=None
 N.save(folder/'RECEIPT_PRIVATE.json',{'receipt':receipt,'included':actual})
 proof=C.verify(f,case,{'submitted':submitted,'estimate':estimate,'padded_gas':padded,'padding_bps':2000,'cap':32000000,'receipt':receipt,'transaction':actual},trace,pre)
 save(N,folder/'FINANCIAL_VERIFICATION.json',proof)
 if not growth:model.activate()
 C.books(f,model)
 tag='0x'+N.keccak256(b'SharesAdded(uint256,uint256,uint256,uint256)').hex();logs=[x for x in receipt['logs']if x['address'].lower()==f.contracts['vault']and x['topics'][0]==tag]
 require(len(logs)==1 and int(logs[0]['topics'][1],16)==identifier,'Actual authentic entrant shares event')
 expected_shares[1000]+=N.words(logs[0]['data'])[0]
 require(f.read('vault','sharesOf(uint256)',identifier)==[expected_shares[1000]],'Actual shares match authentic prestate plus net-NAV issuance')
 require(f.read('zzz','allowance(address,address)',entrant,f.contracts['activation_entry'])==[0 if kind=='ZZZ'else allowance],'Exact ZZZ approval consumed; native preserves existing grant')
 require(f.read('zzz','allowance(address,address)',f.contracts['activation_entry'],f.contracts['vault'])==[0],'Temporary Entry allowance cleared')
 if growth:require(model.books==pre['royalty']['independent_pre_model'].books,'Growth model does not synchronize/enroll any royalties')
 row={'schema':1,'case':label,'kind':kind,'growth':growth,'estimated_gas':estimate,'padded_gas':padded,'cap':32000000,'padding_bps':2000,'actual_receipt_gas':int(receipt['gasUsed'],16),'actual_transaction_hash_local_only':txhash,'financial_sha256':sha(folder/'FINANCIAL_VERIFICATION.json'),'all_financial_guards_and_exact_unit_entitlements_preserved':True,'deferred_assets':sorted(model.faults),'pre_anchor':anchor,'post_anchor':f.head(),'actual_real_Access_Registry':True,'normal_build':f.artifacts.profile,'admitted':True}
 N.save(folder/'RESULT.json',row);f.node.guard();print(json.dumps({'new_case':label,'estimate':estimate,'full20_padded':padded,'receipt_gas':row['actual_receipt_gas']}),flush=True)
 return row


def run(f,N,out,collector):
 entrant='0x000000000000000000000000000000000000b0b1';assets=[N.ZERO]+f.royalty_tokens
 original_shares={i+1:int(v)for i,v in enumerate(f.extra['seeded_shares'])};require(original_shares[1000]==0,'Dormant entrant original source-exact seed')
 initial=f.node.mutate('evm_snapshot',[]);initialhead=f.head();results={};summary={}
 def restore():
  nonlocal initial
  require(f.node.pending is None,'Never revert uncertain submissions')
  require(f.node.mutate('evm_revert',[initial])is True and f.head()==initialhead,'Exact own999 source-equivalent branch restore')
  initial=f.node.mutate('evm_snapshot',[])
 def model():return T.TicketModel(assets,N.SENDER,entrant)
 # A: one complete50k invalid-opcode read fault. LP activation/growth survive;
 # unreadable currency does not enroll the newcomer, even after extra receipts.
 a=model();shares=dict(original_shares);set_fault(f,N,a,[assets[-1]],True)
 results['A-opening-ETH-one-fault']=profile(f,N,a,shares,'A-opening-ETH-one-fault','ETH',False)
 receipt(f,N,a,assets[-1],31,'during-currency-outage')
 results['A-growth-ETH-while-faulted']=profile(f,N,a,shares,'A-growth-ETH-while-faulted','ETH',True)
 summary['A-unavailable']=C.collect(f,N,a,shares,B/'A-while-faulted',all_NFTs=False)
 set_fault(f,N,a,[assets[-1]],False);summary['A-recovery']=sync(f,N,a,assets[-1])
 summary['A-claims']=[claim(f,N,a,assets[-1],900),claim(f,N,a,N.ZERO,600),claim(f,N,a,assets[-1],1000)]
 summary['A-final']=C.collect(f,N,a,shares,B/'A-final',all_NFTs=True)
 N.save(B/'A_MODEL_EVENTS.json',{'events':a.events});restore()
 # B: organic allocations, partial claims, current-owner transfers and actual
 # full-width coefficient spills for ALL64 ERC20 books before the late entrant.
 b=model();shares=dict(original_shares)
 f.configure('royalties','syncAll()',cap=24000000,padding=2500)
 for asset in assets:b.sync(asset)
 C.books(f,b)
 for day,asset,units,ordinal in((3,N.ZERO,1501,1),(4,assets[1],1498,600),(5,assets[-1],1502,900)):
  refresh(f,N,day);receipt(f,N,b,asset,units,'aged-small-cycle');sync(f,N,b,asset);claim(f,N,b,asset,ordinal)
 transfers=[move(f,N,b,600),move(f,N,b,900)]
 huge=2**240+1497
 for index,asset in enumerate(assets[1:]):receipt(f,N,b,asset,huge+index,'organic-wide-round-spill')
 f.configure('royalties','syncAll()',cap=24000000,padding=2500)
 for asset in assets:b.sync(asset)
 summary['B-wide-books']=[C.wide_book(f,b,asset)for asset in assets[1:]]
 require(len(summary['B-wide-books'])==64,'Every actual ERC20 allocation book spilled naturally')
 summary['B-old-owner-transfers']=transfers
 summary['B-incumbent-claims']=[claim(f,N,b,assets[1],1),claim(f,N,b,assets[2],600),claim(f,N,b,assets[-1],900)]
 set_fault(f,N,b,[assets[-1]],True)
 source=f.contracts['zzz'];bounds=f.read('oracle','priceBounds(address)',source);amount=(110*N.UNIT*10**18+bounds[0]-1)//bounds[0]
 prepared={'asset':source,'amount':amount,'policy':f.read('protocol_policy','entryFingerprint()')[0]}
 # New real receipts after preparing economic inputs, before fresh exact gas
 # admission. No outdated estimate/trace is substituted or silently reused.
 for index,asset in enumerate(assets):receipt(f,N,b,asset,1+(index%5),'between-preparation-and-fresh-review')
 results['B-opening-ZZZ-aged-wide-one-fault']=profile(f,N,b,shares,'B-opening-ZZZ-aged-wide-one-fault','ZZZ',False,prepared)
 summary['B-unavailable']=C.collect(f,N,b,shares,B/'B-while-faulted',all_NFTs=False)
 set_fault(f,N,b,[assets[-1]],False);summary['B-recovery']=sync(f,N,b,assets[-1])
 receipt(f,N,b,assets[-1],1501,'after-recovery-newcomer-earns-future');sync(f,N,b,assets[-1])
 summary['B-current-owner-claims']=[claim(f,N,b,assets[1],600),claim(f,N,b,assets[-1],1000),claim(f,N,b,N.ZERO,900)]
 refresh(f,N,18)
 results['B-growth-ZZZ-aged-paid-wide']=profile(f,N,b,shares,'B-growth-ZZZ-aged-paid-wide','ZZZ',True)
 summary['B-final']=C.collect(f,N,b,shares,B/'B-final',all_NFTs=True)
 N.save(B/'B_MODEL_EVENTS.json',{'events':b.events});restore()
 # C: ALL64 currencies fail the complete bounded read. Native ETH entitlement
 # and LP activation survive, then each recovered currency protects the old
 # opening cohort before new enrollment. Healthy assets progress independently.
 c=model();shares=dict(original_shares);set_fault(f,N,c,assets[1:],True)
 results['C-opening-ZZZ-all64-faulted']=profile(f,N,c,shares,'C-opening-ZZZ-all64-faulted','ZZZ',False)
 summary['C-unavailable']=C.collect(f,N,c,shares,B/'C-all64-unavailable',all_NFTs=False)
 for asset in assets[1:33]:set_fault(f,N,c,[asset],False);sync(f,N,c,asset)
 receipt(f,N,c,assets[1],1501,'healthy-asset-after-partial-recovery');sync(f,N,c,assets[1])
 receipt(f,N,c,assets[-1],47,'still-faulted-late-inbox')
 summary['C-partial-recovery']=C.collect(f,N,c,shares,B/'C-partial-recovery',all_NFTs=False)
 for asset in assets[33:]:set_fault(f,N,c,[asset],False);sync(f,N,c,asset)
 summary['C-claims']=[claim(f,N,c,assets[1],1000),claim(f,N,c,assets[-1],1000),claim(f,N,c,assets[-1],900)]
 summary['C-final']=C.collect(f,N,c,shares,B/'C-final',all_NFTs=True)
 N.save(B/'C_MODEL_EVENTS.json',{'events':c.events});N.save(B/'SCENARIO_SUMMARY.json',summary)
 f.artifacts.check_sources()
 require(len(results)==5 and all(v['admitted']for v in results.values()),'All five NEW intended gas profiles admitted')
 N.save(B/'RESULT.json',{'schema':1,'pass':True,'cases':results,'five_NEW_cases_not_old_normal_retests':True,'all64_actual_wide_coefficient_books':True,'organic_days':30,'actual_claim_transactions':len(summary['A-claims'])+len(summary['B-incumbent-claims'])+len(summary['B-current-owner-claims'])+len(summary['C-claims'])+3,'actual_NFT_transfers':2,'unchanged_Entry_cap':32000000,'unchanged_padding_bps':2000,'claims_cap':12000000,'claims_padding_bps':2000,'sync_cap':24000000,'sync_padding_bps':2500,'provider_fees_or_production_approval':False,'public_transactions':0})
 return results
