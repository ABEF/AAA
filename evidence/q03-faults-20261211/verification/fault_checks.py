"""NEW fault/aged-state proof adapters; production source/artifacts stay untouched."""
import copy,hashlib,importlib.util,inspect,json,sys,textwrap
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
OLD=R/'cache-q03-fullgraph-20261203'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def require(ok,message):
 if not ok:raise ValueError(message)

def load_module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

require(sha(OLD/'gas_financial_v2.py')=='5e293cfed8c88f57b7c7b89fd697cb19eeb024ad0a00924298b3e3d013c3ffc8','Unchanged admitted financial checks')
F=load_module(OLD/'gas_financial_v2.py','q03_new_fault_reused_financial')
BOOK_KEYS=('eligibleCount','eligibleWeight','accounted','liabilities','openingPool','orphaned','allocationCursor')

def books(f,model,block='latest',only_assets=None):
 N=type(f).restore.__globals__['N'];out=[]
 for asset in (model.assets if only_assets is None else only_assets):
  expected=model.expected_books(asset)
  actual={key:f.read('royalties',key+'(address)',asset,block=block)[0]for key in BOOK_KEYS}
  actual['actual_raw_balance']=int(f.rpc.call('eth_getBalance',[f.contracts['royalties'],block]),16)if asset==N.ZERO else f.read(asset,'balanceOf(address)',f.contracts['royalties'],block=block)[0]
  require(actual==expected,'Actual exact royalty books differ from independent model: '+asset)
  if asset not in model.faults:
   require(f.read('royalties','pending(address)',asset,block=block)==[model.books[asset]['pending']],'Actual pending inbox delta')
  out.append({'asset':asset,**actual,'unavailable':asset in model.faults})
 return out

def bitmap(f,model,block):
 from zzz_ops.abi import keccak256
 layout=f.artifacts.contract('ZZZRoyaltyRewards')[1]['storageLayout']
 row=next(x for x in layout['storage']if x['label']=='enrollment');root=int(row['slot'])
 record=layout['types'][layout['types'][row['type']]['value']]
 members={x['label']:x for x in record['members']}
 require(set(members)=={'roundsAt','ends'}and int(members['roundsAt']['slot'])==0 and int(members['ends']['slot'])==1,'Exact normal enrollment layout')
 out=[]
 for asset in model.assets:
  base=int.from_bytes(keccak256(int(asset,16).to_bytes(32,'big')+root.to_bytes(32,'big')),'big')
  values=[int(f.rpc.call('eth_getStorageAt',[f.contracts['royalties'],hex((base+1+i)%2**256),block]),16)for i in range(4)]
  actual=[i+1 for i in range(1000)if values[i>>8]&(1<<(i&255))]
  expected=model.books[asset]['boundaries'];require(actual==expected and values[-1]>>232==0,'Exact per-currency deferred enrollment bitmap')
  birth=model.books[asset]['birth1000']
  if birth is not None:
   slot='0x'+keccak256((1000).to_bytes(32,'big')+base.to_bytes(32,'big')).hex()
   require(int(f.rpc.call('eth_getStorageAt',[f.contracts['royalties'],slot,block]),16)==birth,'Exact full-width newcomer birth coefficient')
  out.append({'asset':asset,'words':[hex(v)for v in values],'boundary_count':len(actual),'newcomer_birth_round':str(birth)if birth is not None else None})
 return {'verified':True,'actual_storage_reads':260+sum(x['newcomer_birth_round']is not None for x in out),'all_deferred_and_recovered_boundaries_exact':True,'assets':out}

def wide_book(f,model,asset):
 from zzz_ops.abi import keccak256
 N=type(f).restore.__globals__['N'];layout=f.artifacts.contract('ZZZRoyaltyRewards')[1]['storageLayout']
 root=int(next(x for x in layout['storage']if x['label']=='allocationBooks')['slot'])
 first=keccak256(int(asset,16).to_bytes(32,'big')+root.to_bytes(32,'big'))
 base=int.from_bytes(keccak256((1).to_bytes(32,'big')+first),'big')
 packed=int(f.rpc.call('eth_getStorageAt',[f.contracts['royalties'],hex(base),'latest']),16)
 wide=int(f.rpc.call('eth_getStorageAt',[f.contracts['royalties'],hex(base+1),'latest']),16)
 expected=model.books[asset]['rounds'];require(expected>=2**223 and packed>>255==1 and wide==expected,'Actual naturally credited223bit coefficient spill')
 return {'asset':asset,'actual_packed':hex(packed),'actual_wide_rounds':str(wide),'independent_rounds':str(expected),'actual_receipt_and_sync_only':True,'protocol_storage_mutators_used':False}

def capture(f,case,model):
 m=F.tools();pins=F.addresses(f,case);anchor=f.head();require(anchor==case['anchor'],'Exact captured new case anchor')
 read=F.read_at(f,anchor['number']);royalty=pins['royalties']
 require(f.read('royalties','activationCount()')==[model.active]and f.read('royalties','totalWeight()')==[1499 if model.active==999 else 1500],'Exact active cohort before case')
 require(f.read('royalties','assetCount()')==[65]and f.read('royalties','assetCapacity()')==[64]and f.read('protocol_policy','royaltyBalanceGas()')==[50000]and f.read('protocol_policy','royaltySyncGas()')==[1000000],'Unchanged exact currency/read limits')
 monetary=books(f,model,anchor['number']);work={'currencies':monetary,'growth':case['growth'],'opening':any(not v['initial']for v in model.books.values()),'fault_assets':sorted(model.faults),'fault_count':len(model.faults),'read_cap':50000,'all65_currencies_verified':True,'independent_pre_model':copy.deepcopy(model)}
 physical=F.physical(f,pins,read,type(f).restore.__globals__['N'].POOL)
 fees=[]
 for asset in(F.ZERO,pins['zzz']):
  reserve=F.number(read,pins['fees'],'compoundBalance(uint256,address)',f.bucket,asset)
  liability=F.number(read,pins['rewards'],'liabilities(address)',asset)
  fees.append({'asset':asset,**m.compound_prestate(reserve,liability,case['growth'])})
 return {'schema':1,'anchor':anchor,'pins':pins,'physical':physical,'royalty':work,'assets':model.assets,'fee_categories':fees,'enrollment_storage_proof':bitmap(f,model,anchor['number']),'target_shares_before':f.read('vault','sharesOf(uint256)',case['nft_id'])[0],'helper_pins':F.PINS,'checker_sha256':sha(__file__)}

def royalty_trace(trace,case,royalty,assets,workload):
 m=F.tools();allframes=list(m.frames(trace));growth=workload['growth'];faults=set(workload['fault_assets']);pre=workload['independent_pre_model']
 balance_data=m.selector('balanceOf(address)')+royalty[2:].rjust(64,'0');syncselector=m.selector('syncForActivation(address,uint256)')
 reads=[x for x in allframes if x.get('type')=='STATICCALL'and x.get('from','').lower()==royalty and x.get('to','').lower()in assets[1:]and x.get('input','').lower()==balance_data]
 syncs=[x for x in allframes if x.get('type')=='CALL'and x.get('from','').lower()==royalty and x.get('to','').lower()==royalty and x.get('input','').startswith(syncselector)]
 require(len(reads)==len(syncs)==(0 if growth else 64),'Exact64 bounded activation reads; none during growth')
 details=[]
 for asset in assets[1:]:
  if growth:continue
  rr=[x for x in reads if x['to'].lower()==asset];ss=[x for x in syncs if '0x'+m.decode_words('0x'+x['input'][10:])[0][-40:]==asset]
  require(len(rr)==len(ss)==1,'One exact isolated frame/read per asset');r,s=rr[0],ss[0];limits=int(m.decode_words('0x'+s['input'][10:])[1],16)
  require(limits in(50000,(1<<32)|50000)and m.quantity(s['gas'])<=1000000 and m.quantity(r['gas'])==50000 and m.quantity(r['gasUsed'])<=50000,'Exact unweakened read/frame gas')
  bad=asset in faults
  if bad:require(s.get('error')and s.get('output')==m.selector('ActivationReadUnavailable()')and r.get('error'),'Only authenticated actual unreadable asset deferred')
  else:require(not s.get('error')and not r.get('error')and int(r['output'],16)==pre.expected_books(asset)['actual_raw_balance']and m.quantity(r['gasUsed'])>=45000,'Healthy slow asset retains exact correct balance and completes')
  details.append({'asset':asset,'faulted':bad,'actual_balance_read_gas':m.quantity(r['gasUsed']),'cap':50000,'frame_gas':m.quantity(s['gas']),'full_frame_witness':bool(limits>>32)})
 logs=[x for frame in allframes for x in frame.get('logs',[])if x.get('address','').lower()==royalty]
 allocation=m.topic('RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)');deferred=m.topic('RoyaltyAssetDeferred(uint256,address)');active=m.topic('Activated(uint256,uint256)')
 observed=[x for x in logs if x.get('topics',[None])[0]==allocation]
 expected={}if growth else {a:v for a,v in pre.clone().activate().items()if v['amount']}
 require(len(observed)==len(expected),'Every exact allocation event present')
 seen=set()
 for log in observed:
  asset='0x'+log['topics'][1][-40:];v=expected[asset];require(asset not in seen,'No duplicate allocation');seen.add(asset)
  require([int(v,16)for v in m.decode_words(log['data'])]==[v['amount'],v['count'],v['weight'],v['cursorBefore'],v['cursorAfter']],'Exact independent prejoin cohort/cursor allocation')
 observedfaults=[x for x in logs if x.get('topics',[None])[0]==deferred]
 require(len(observedfaults)==(0 if growth else len(faults))and {'0x'+x['topics'][2][-40:]for x in observedfaults}==(set()if growth else faults),'Exact deferred asset event set')
 activations=[x for x in logs if x.get('topics',[None])[0]==active];require(len(activations)==(0 if growth else 1),'One fresh activation event; no growth enrollment')
 if activations:require(int(activations[0]['topics'][1],16)==case['nft_id']and [int(v,16)for v in m.decode_words(activations[0]['data'])]==[1],'Exact actual Common newcomer')
 return {'verified':True,'reads':details,'allocations_to_exact_independent_prejoin_cohort':len(observed),'deferred_currencies':sorted(faults)if not growth else [],'growth_performed_no_royalty_intake':growth,'independent_ticket_model_not_uniform2996_assumption':True}

# Preserve every original financial envelope, marginal-LP, net-NAV, reserve,
# receipt and both-leg check. Only replace its single hardcoded royalty-trace
# call with the NEW generalized independently modeled checker above.
_source=textwrap.dedent(inspect.getsource(F.verify));_old="m.royalty_trace(trace, normalized_case, pins['royalties'], prestate['assets'], prestate['royalty'])"
require(_source.count(_old)==1,'One exact original royalty expectation call')
_revised=_source.replace(_old,"royalty_trace(trace, normalized_case, pins['royalties'], prestate['assets'], prestate['royalty'])")
_ns=dict(vars(F));_ns.update(__file__=__file__,royalty_trace=royalty_trace);exec(compile(_revised,'<NEW_Q03_fault_financial_expectations>','exec'),_ns)
verify=_ns['verify']

def collect(f,N,model,expected_shares,folder,*,all_NFTs=True):
 """All healthy actual claims; faulted views are explicit unavailability, never0."""
 old=load_module(R/'evidence/q03-fullgraph-20261203/verification/verify_rights_v2.py','q03_fault_probe_encoding')
 compiled_path=OLD/'rights-compile-001/OUTPUT.json';require(sha(compiled_path)==old.COMPILED_SHA,'Exact unchanged constructor-only probes')
 compiled=json.loads(compiled_path.read_bytes())['contracts']['RightsProbe.sol'];anchor=f.head();height=anchor['number'];before=len(f.node.records)
 def probe(name,args):
  code=compiled[name]['evm']['bytecode']['object'];return N.words(f.rpc.call('eth_call',[{'from':N.SENDER,'data':'0x'+code+args.hex(),'gas':hex(24000000)},height]))
 healthy=[a for a in model.assets if a not in model.faults];projections={a:model.projected(a)for a in healthy};rows=[]
 ordinals=range(1,1001,4)if all_NFTs else(1,597,897,997)
 for first in ordinals:
  count=min(4,1001-first);args=b''.join(old.word(v)for v in(f.contracts['nft'],f.contracts['royalties'],first,count,160,len(healthy),*healthy));result=probe('Q03RoyaltyRightsProbe',args)
  require(len(result)==4+count+count*len(healthy)and result[:3]==[64,(3+count)*32,count],'Exact generalized healthy royalty matrix ABI')
  ids=result[3:3+count];require(ids==f.ids[first-1:first-1+count]and result[3+count]==count*len(healthy),'Exact genuinely minted matrix IDs')
  values=result[4+count:]
  for i,identifier in enumerate(ids):
   ordinal=first+i;actual=values[i*len(healthy):(i+1)*len(healthy)];expected=[projections[a][ordinal]for a in healthy];require(actual==expected,'Every actual healthy claim equals independent exact-unit history')
   rows.append([ordinal,identifier,*actual])
 # Real failed balance call path, with a bounded read, proves unavailable data;
 # do not insert fabricated zero claims for a deliberately unreadable currency.
 unavailable=[]
 for asset in sorted(model.faults):
  try:f.rpc.call('eth_call',[{'from':N.SENDER,'to':f.contracts['royalties'],'data':N.encode('claimable(uint256,address)',f.ids[0],asset),'gas':hex(100000)},height])
  except N.LocalRPCError as error:unavailable.append({'asset':asset,'unavailable':True,'error':error.error})
  else:raise ValueError('Faulted currency must not be reported as a successful amount')
 lprows=[]
 for first in(range(1,1001,16)if all_NFTs else(1,593,897,985)):
  count=min(16,1001-first);args=b''.join(old.word(v)for v in(f.contracts['nft'],f.contracts['vault'],f.contracts['membership'],f.contracts['rewards'],f.contracts['royalties'],f.contracts['zzz'],first,count));result=probe('Q03LPRightsProbe',args)
  require(result[:2]==[32,count*10]and len(result)==2+count*10,'Exact owner/share/membership/LP matrix')
  for i in range(count):
   ordinal=first+i;r=result[2+i*10:2+(i+1)*10];active=ordinal!=1000 or model.active==1000
   require(r[:8]==[ordinal,f.ids[ordinal-1],int(model.owners[ordinal],16),f.bucket if active else 0,expected_shares[ordinal],int(active),old.weight(ordinal)if active else 0,model.ticket[ordinal]if active else 0],'Every actual current owner/principal share/LP membership/royalty ticket matches independent events')
   lprows.append(r)
 lpbooks=[]
 if all_NFTs:
  require(sum(x[4]for x in lprows)==f.read('vault','bucketTotalShares(uint256)',f.bucket,block=height)[0],'All actual shares exhaust supply')
  for index,asset in enumerate((N.ZERO,f.contracts['zzz'])):
   total=sum(x[8+index]for x in lprows);liability=f.read('rewards','liabilities(address)',asset,block=height)[0];orphan=f.read('rewards','orphaned(address)',asset,block=height)[0]
   balance=int(f.rpc.call('eth_getBalance',[f.contracts['rewards'],height]),16)if asset==N.ZERO else f.read(asset,'balanceOf(address)',f.contracts['rewards'],block=height)[0]
   require(total==liability and balance==liability+orphan,'All actual LP claimables reconcile to funded backing');lpbooks.append({'asset':asset,'claimable_sum':total,'liabilities':liability,'orphaned':orphan,'actual_balance':balance})
  for j,asset in enumerate(healthy):require(sum(r[j+2]for r in rows)==model.books[asset]['received']-model.books[asset]['paid'],'All original royalty units remain assigned or paid exactly')
 actualbooks=books(f,model,height);require(f.head()==anchor,'Whole snapshot proof stayed on one exact anchor')
 folder.mkdir(parents=True,exist_ok=False)
 parts=[]
 for start in range(0,len(rows),100):
  path=folder/f'ROYALTY_ROWS_{start//100+1}.json';N.save(path,{'rows':rows[start:start+100]});require(path.stat().st_size<=1048576,'Bounded public proof partition');parts.append({'path':path.name,'sha256':sha(path),'NFTs':len(rows[start:start+100])})
 N.save(folder/'LP_ROWS.json',{'rows':lprows});require((folder/'LP_ROWS.json').stat().st_size<=1048576,'Bounded LP proof')
 summary={'schema':1,'pass':True,'anchor':anchor,'all_NFTs':all_NFTs,'actual_royalty_views':len(rows)*len(healthy),'actual_LP_views':len(lprows)*2,'healthy_assets':healthy,'unavailable_assets':unavailable,'actual_books':actualbooks,'LP_books':lpbooks,'royalty_rows':parts,'LP_rows_sha256':sha(folder/'LP_ROWS.json'),'NFTs':len(rows),'independent_exact_unit_royalty_history':True,'LP_individual_entitlement_formula_independently_recomputed':False,'prototype_sources_only_no_adoption':True,'RPC_records':len(f.node.records)-before}
 N.save(folder/'SUMMARY.json',summary);return summary
