"""Offline exact recorded payout/transfer proof; no RPC/EVM/test execution."""
import collections,gzip,hashlib,json,re,sys
from bisect import bisect_left,bisect_right
from pathlib import Path
R=Path(__file__).resolve().parents[2];B=R/'cache-q03-faults-20261211';OUT=Path(__file__).resolve().parent
RPC=B/'reconstruction-001/node/rpc-records.json.gz';JOURNAL=B/'reconstruction-001/setup-transactions.json'
H=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(Path(p).read_bytes())
def need(ok,why):
 if not ok:raise ValueError(why)
def sha(path):return H(Path(path).read_bytes())
def n(value):return int(value,16)if isinstance(value,str)else value
def words(value):
 need(isinstance(value,str)and re.fullmatch(r'0x(?:[0-9a-fA-F]{64})*',value),'Exact static word ABI')
 return [int(value[i:i+64],16)for i in range(2,len(value),64)]
def save(name,value):
 raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode();need(len(raw)<=1048576,'Bounded compact evidence')
 with(OUT/name).open('xb')as handle:handle.write(raw)
 return H(raw)
def main():
 need(sha(JOURNAL)=='1b91af74c743c4e4b0e8ff4159263b766acb536ae2f12bf06a738d5828557c18','Sealed new control/claim journal')
 need(sha(RPC)=='2ed0ca57886bbd5f88523834401ef7dfee07949c6e965a42b8768ef6c494198a','Sealed own RPC capture')
 need(load(B/'reconstruction-001/STOP.json')['pending']is None and load(B/'reconstruction-001/STOP.json')['owned_node_stopped'],'Stopped no-pending capture only')
 abi=R/'zzz_ops/abi.py';need(sha(abi)=='c4c755f1a9bf8db70b1ecb81e2b4e6765581961289f6f550502983e375293d91','Exact pure ABI helper')
 sys.path.insert(0,str(R));from zzz_ops.abi import keccak256
 selector=lambda signature:'0x'+keccak256(signature.encode())[:4].hex()
 topic=lambda signature:'0x'+keccak256(signature.encode()).hex()
 rows=load(JOURNAL);need(len(rows)==509,'Exact new included control/claim population')
 compressed=RPC.read_bytes()
 with gzip.GzipFile(fileobj=__import__('io').BytesIO(compressed))as stream:
  raw=stream.read(512*1024*1024+1)
 need(len(raw)<=512*1024*1024,'Offline capture decoding bound; no runtime bound changed')
 records=json.loads(raw);raw_sha=H(raw);del raw,compressed
 context=load(R/'cache-q03-fullgraph-20261203/live-001/PREFIX_CONTEXT_PRIVATE.json');pins=context['contracts'];ids=context['ids'];royalty=pins['royalties'];nft=pins['nft'];zero='0x'+'0'*40
 method=lambda i:records[i]['request']['method']
 params=lambda i:records[i]['request'].get('params',[])
 response=lambda i:records[i]['response']
 result=lambda i:response(i).get('result')
 counts=collections.Counter(method(i)for i in range(len(records)))
 mutations=[i for i in range(len(records))if method(i)in('eth_sendTransaction','evm_mine','evm_revert','anvil_setStorageAt','anvil_setBalance','anvil_setCode','anvil_loadState')]
 send_index=collections.defaultdict(list);receipts=collections.defaultdict(list);heads=[]
 for i in range(len(records)):
  if method(i)=='eth_sendTransaction'and isinstance(result(i),str):send_index[result(i)].append(i)
  elif method(i)=='eth_getTransactionReceipt'and isinstance(result(i),dict):receipts[result(i)['transactionHash']].append(i)
  elif method(i)=='eth_getBlockByNumber'and isinstance(result(i),dict):heads.append(i)
 def mutation_span(i):
  at=bisect_left(mutations,i);return (mutations[at-1]if at else-1,mutations[at+1]if at+1<len(mutations)else len(records))
 def header_in_span(low,high,*,height=None,hash_value=None):
  matches=[i for i in heads if low<i<high and(height is None or n(result(i)['number'])==height)and(hash_value is None or result(i)['hash']==hash_value)]
  need(matches,'Recorded header binds balance interval')
  i=matches[-1];h=result(i);return {'RPC_index':i,'number':n(h['number']),'hash':h['hash'],'stateRoot':h['stateRoot']}
 def balance_state_binding(low,high,height,*,hash_value=None,balance_index):
  matches=[i for i in heads if low<i<high and n(result(i)['number'])==height and(hash_value is None or result(i)['hash']==hash_value)]
  if matches:
   i=matches[-1];h=result(i);return {'kind':'recorded_full_header','RPC_index':i,'number':height,'hash':h['hash'],'stateRoot':h['stateRoot'],'full_header_available':True}
  # Adjacent claims do not force a new latest-header read in the actual fixture.
  # Bind latest-balance reads by the actual successful receipt and the verified
  # absence of any intervening mutating request. Never invent missing headers.
  candidates=[i for i in range(low+1,min(high,balance_index+1))if method(i)=='eth_getTransactionReceipt'and isinstance(result(i),dict)and n(result(i).get('status','0x0'))==1 and n(result(i)['blockNumber'])==height and(hash_value is None or result(i)['blockHash']==hash_value)]
  need(candidates,'Actual successful receipt binds stable latest-balance interval')
  i=candidates[-1];receipt=result(i)
  return {'kind':'successful_receipt_in_no_other_mutation_interval','RPC_index':i,'number':height,'hash':receipt['blockHash'],'stateRoot':None,'full_header_available':False,'scope':'latest-balance read on own single-writer isolated lab; receipt hash/height, not independently captured full header or account-state root'}
 def rpc_digest(i):return H(json.dumps(records[i],sort_keys=True,separators=(',',':')).encode())
 def balance_matches(i,asset,owner):
  if 'error'in response(i):return False
  p=params(i)
  if asset==zero:return method(i)=='eth_getBalance'and len(p)==2 and p[0].lower()==owner and p[1]=='latest'and isinstance(result(i),str)
  data=selector('balanceOf(address)')+owner[2:].rjust(64,'0')
  return method(i)=='eth_call'and len(p)==2 and p[1]=='latest'and p[0].get('to','').lower()==asset and p[0].get('data','').lower()==data and n(p[0].get('from','0x0'))!=0 and isinstance(result(i),str)and re.fullmatch(r'0x[0-9a-fA-F]{64}',result(i))is not None
 def immutable_row(index,row):
  path=B/'reconstruction-001'/f'tx-{index+1:04d}.json';intent=B/'reconstruction-001'/f'intent-{index+1:04d}.json'
  need(load(path)==row,'Immutable tx artifact equals sealed journal row');review=load(intent)
  need(review['submitted']==row['submitted']and review['estimate']==row['estimate']and review['padding_bps']==row['padding_bps']and review['cap']==row['cap'],'Durable exact unsigned review before included submission')
  need(review['padded']==row['padded_gas'],'Exact rounded padded review')
  return {'transaction_artifact':path.relative_to(R).as_posix(),'transaction_sha256':sha(path),'intent_artifact':intent.relative_to(R).as_posix(),'intent_sha256':sha(intent),'journal_row':index}
 claims=[]
 for index,row in enumerate(rows):
  if not row['label'].startswith('actual royalty claim NFT'):continue
  receipt=row['receipt'];submitted=row['submitted'];actual=row['transaction'];txhash=receipt['transactionHash'];locations=send_index[txhash]
  need(len(locations)==1,'One observed actual claim submission, never resend');sent=locations[0]
  need(params(sent)==[submitted]and actual['hash']==txhash and actual['input']==submitted['data']and actual['nonce']==submitted['nonce']and actual['from']==submitted['from'],'Actual claim exact reviewed envelope')
  need(submitted['to']==royalty and n(submitted['value'])==0 and submitted['data'].startswith(selector('claim(uint256,address)')),'Exact direct royalty claim selector/value')
  callwords=words('0x'+submitted['data'][10:]);need(len(callwords)==2,'Exact claim inputs');identifier,assetnum=callwords;asset='0x'+f'{assetnum:040x}';owner=submitted['from'].lower();ordinal=ids.index(identifier)+1
  need(row['label']=='actual royalty claim NFT'+str(ordinal),'Actual claim ID/ordinal')
  logs=[x for x in receipt['logs']if x['address'].lower()==royalty and x['topics'][0]==topic('Claimed(uint256,address,address,uint256)')]
  need(len(logs)==1,'One exact payout event');event=logs[0];amounts=words(event['data']);need(len(amounts)==1,'One exact claim amount');amount=amounts[0]
  need([n(v)for v in event['topics'][1:]]==[identifier,assetnum,n(owner)],'Event binds exact NFT/currency/payee')
  need(n(receipt['status'])==1 and words(row['simulation_return'])==[amount],'Successful actual and simulated payout')
  need(row['cap']==12000000 and row['padding_bps']==2000 and row['padded_gas']==(row['estimate']*120+99)//100<=12000000 and n(submitted['gas'])==row['padded_gas'],'Unchanged claim budget/full padding')
  left,right=mutation_span(sent)
  before=[i for i in range(left+1,sent)if balance_matches(i,asset,owner)]
  after=[i for i in range(sent+1,right)if balance_matches(i,asset,owner)]
  need(before and after,'Actual isolated payee balance observations around claim');bi=before[-1];ai=after[0]
  matching_receipts=[i for i in receipts[txhash]if sent<i<ai and result(i)==receipt];need(matching_receipts,'Actual successful receipt precedes after-balance observation')
  ri=matching_receipts[0];before_value=n(result(bi));after_value=n(result(ai));gas=n(receipt['gasUsed'])*n(receipt['effectiveGasPrice']);delta=amount-gas if asset==zero else amount
  need(after_value-before_value==delta,'Actual recipient payout delta, native network gas separate')
  preheader=balance_state_binding(left,sent,n(receipt['blockNumber'])-1,balance_index=bi);postheader=balance_state_binding(sent,right,n(receipt['blockNumber']),hash_value=receipt['blockHash'],balance_index=ai)
  need(postheader['number']==n(receipt['blockNumber']),'Post-balance same included block')
  provenance=immutable_row(index,row)
  claims.append({'ordinal':ordinal,'NFT_id':str(identifier),'asset':asset,'payee':owner,'amount':str(amount),'transaction_hash_local_only':txhash,'receipt_block_hash':receipt['blockHash'],'receipt_block_number':n(receipt['blockNumber']),'receipt_gas':n(receipt['gasUsed']),'effective_gas_price_wei':str(n(receipt['effectiveGasPrice'])),'network_gas_cost_wei':str(gas),'recipient_balance_before':str(before_value),'recipient_balance_after':str(after_value),'recipient_delta':str(after_value-before_value),'expected_recipient_delta':str(delta),'native_gas_separate':asset==zero,'included_actual_payout_verified':True,'budget':row['cap'],'full_padding_bps':row['padding_bps'],'estimate':row['estimate'],'padded_gas':row['padded_gas'],'actual_submission_RPC_index':sent,'successful_receipt_RPC_index':ri,'before_balance_RPC_index':bi,'after_balance_RPC_index':ai,'before_balance_record_sha256':rpc_digest(bi),'after_balance_record_sha256':rpc_digest(ai),'pre_balance_header':preheader,'post_balance_header':postheader,'no_other_mutating_transaction_between_balance_observations':True,**provenance})
 need(len(claims)==15,'All15 actual royalty payout receipts, including zero claims')
 transfers=[]
 for index,row in enumerate(rows):
  if not row['label'].startswith('actual NFT ownership transfer '):continue
  tx=row['submitted'];receipt=row['receipt'];hash_value=receipt['transactionHash'];sent=send_index[hash_value];need(len(sent)==1,'One actual transfer send');sent=sent[0]
  need(tx['to']==nft and tx['data'].startswith(selector('transferFrom(address,address,uint256)')),'Actual NFT transfer target/selector')
  arguments=words('0x'+tx['data'][10:]);need(len(arguments)==3,'Exact transfer inputs');old,new,identifier=arguments;old='0x'+f'{old:040x}';new='0x'+f'{new:040x}';ordinal=ids.index(identifier)+1
  need(tx['from']==old and n(receipt['status'])==1 and params(sent)==[tx],'Successful authorized transfer exact envelope')
  logs=[e for e in receipt['logs']if e['address'].lower()==nft and e['topics'][0]==topic('Transfer(address,address,uint256)')]
  need(len(logs)==1 and [n(v)for v in logs[0]['topics'][1:]]==[n(old),n(new),identifier]and logs[0]['data']=='0x','Exact ERC721 current-owner transfer event')
  left,right=mutation_span(sent);candidates=[]
  for i in range(sent+1,right):
   p=params(i)
   if method(i)=='eth_call'and len(p)==2 and p[0].get('from','').lower()==old and p[0].get('to','').lower()==royalty and p[0].get('data','').startswith(selector('claim(uint256,address)'))and words('0x'+p[0]['data'][10:])[0]==identifier and 'error'in response(i):candidates.append(i)
  need(len(candidates)==1,'One exact old-owner claim refusal');ei=candidates[0];error=response(ei)['error'];need(error.get('data')==selector('Unauthorized()'),'Specific authenticated Unauthorized refusal')
  before_nonce=[i for i in range(sent+1,ei)if method(i)=='eth_getTransactionCount'and params(i)==[old,'latest']and 'result'in response(i)]
  after_nonce=[i for i in range(ei+1,right)if method(i)=='eth_getTransactionCount'and params(i)==[old,'latest']and 'result'in response(i)]
  need(before_nonce and after_nonce,'Actual nonce before/after unauthorized simulation');nb=before_nonce[-1];na=after_nonce[0];need(result(nb)==result(na),'Rejected claim consumes no nonce')
  hb=header_in_span(sent,ei,hash_value=receipt['blockHash']);ha=header_in_span(ei,right,hash_value=receipt['blockHash']);need(hb=={**ha,'RPC_index':hb['RPC_index']},'Rejected claim changes no exact head/account root')
  owner_data=selector('ownerOf(uint256)')+f'{identifier:064x}';owners=[i for i in range(sent+1,ei)if method(i)=='eth_call'and len(params(i))==2 and params(i)[0].get('to','').lower()==nft and params(i)[0].get('data')==owner_data and 'result'in response(i)]
  need(owners and words(result(owners[-1]))==[n(new)],'Actual ownerOf confirms new owner before old-owner rejection')
  transfers.append({'ordinal':ordinal,'NFT_id':str(identifier),'old_owner':old,'new_owner':new,'transfer_transaction_hash_local_only':hash_value,'transfer_receipt_block_hash':receipt['blockHash'],'actual_submission_RPC_index':sent,'actual_ownerOf_RPC_index':owners[-1],'old_owner_claim_RPC_index':ei,'old_owner_error_selector':selector('Unauthorized()'),'old_owner_error_record_sha256':rpc_digest(ei),'nonce_before_RPC_index':nb,'nonce_after_RPC_index':na,'nonce_before':result(nb),'nonce_after':result(na),'head_before':hb,'head_after':ha,'rejected_simulation_changes_no_head_or_nonce':True,**immutable_row(index,row)})
 need(len(transfers)==2,'All two genuine NFT ownership transfers')
 profile_hashes=set();profile_rows=[]
 for path in sorted((B/'cases').glob('*/RECEIPT_PRIVATE.json')):
  value=load(path);profile_hashes.add(value['receipt']['transactionHash']);profile_rows.append(value)
 need(len(profile_rows)==len(profile_hashes)==5,'Five NEW measured Entry transactions')
 need(len(send_index)==sum(len(v)for v in send_index.values())==1500 and counts['eth_sendTransaction']==1500,'Exact986 fixture replay+509 new control/claim+5 measured sends')
 need(set(r['receipt']['transactionHash']for r in rows).isdisjoint(profile_hashes),'No profile/control coverage double counting')
 entry_estimates=[i for i in range(len(records))if method(i)=='eth_estimateGas'and params(i)and params(i)[0].get('to','').lower()==pins['activation_entry']]
 entry_traces=[i for i in range(len(records))if method(i)=='debug_traceCall'and params(i)and params(i)[0].get('to','').lower()==pins['activation_entry']]
 need(len(entry_estimates)==len(entry_traces)==5,'Exactly five NEW Entry estimates and financial traces')
 totals={'schema':1,'kind':'offline_exact_recorded_workload_classification','RPC_capture_gzip_sha256':sha(RPC),'RPC_capture_decoded_sha256':raw_sha,'RPC_records':len(records),'methods':dict(sorted(counts.items())),'all_actual_submission_requests':1500,'fixture_known_included_reconstruction_submissions':986,'new_control_funding_sync_claim_transfer_submissions':509,'new_Entry_profile_submissions':5,'all_actual_estimateGas_requests':counts['eth_estimateGas'],'new_Entry_estimates':5,'other_control_claim_sync_setup_estimates':counts['eth_estimateGas']-5,'all_actual_traceCall_requests':counts['debug_traceCall'],'new_Entry_trace_calls':5,'profile_tests_or_estimates_rerun_during_fixture_reconstruction':0,'raw_capture_read_only_no_RPC_or_EVM_used':True,'reconstruction_adds_no_qualification_coverage':True}
 proof={'schema':1,'pass':True,'kind':'offline_actual_recipient_delta_and_current_owner_authorization','source_sha256':sha(__file__),'RPC_capture_private_path':RPC.relative_to(R).as_posix(),'RPC_capture_gzip_sha256':sha(RPC),'RPC_capture_decoded_sha256':raw_sha,'sealed_setup_journal_sha256':sha(JOURNAL),'claims':claims,'claim_count':15,'transfers':transfers,'transfer_count':2,'native_claim_count':sum(c['native_gas_separate']for c in claims),'zero_amount_claim_count':sum(c['amount']=='0'for c in claims),'amounts_are_original_currency_units_not_USD':True,'network_gas_is_not_income':True,'all_payouts_are_selected_NFT_claims_not1000_holder_transactions':True,'no_new_RPC_EVM_or_test_execution':True,'no_public_transactions_or_provider_fee_qualification':True,'raw_RPC_capture_and_full_operational_configuration_not_published':True}
 proofsha=save('PAYOUT_AND_OWNERSHIP_REVIEW_V2.json',proof);countsha=save('RECORDED_WORKLOAD_COUNTS_V2.json',totals)
 print(json.dumps({'offline_payout_review_pass':True,'claims':15,'native_claims':proof['native_claim_count'],'zero_claims':proof['zero_amount_claim_count'],'transfers':2,'all_submissions':1500,'all_estimates':counts['eth_estimateGas'],'Entry_estimates':5,'all_traces':counts['debug_traceCall'],'payout_sha256':proofsha,'counts_sha256':countsha,'source_sha256':sha(__file__)}))
if __name__=='__main__':main()