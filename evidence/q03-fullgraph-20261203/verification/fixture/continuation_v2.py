"""Private source-bound continuation of the NEW genuine39 graph, never existing chains."""
import copy,gzip,hashlib,importlib.util,inspect,json,math,sys,time,textwrap
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
spec=importlib.util.spec_from_file_location('q03_preflight_source',B/'run_preflight.py');Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
N=Q.N;N.WORK=B
require=N.require;save=N.save;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ENTRANT='0x000000000000000000000000000000000000b0b1'
REVIEW='0x'+N.keccak256(b'Q03 REAL ACCESS REGISTRY FULL GRAPH 20261203').hex()

class Node(N.OwnedNode):
 """NEW owned child starts with the exact unchanged native snapshot via CLI."""
 def load_exact(self,document):
  raw=bytes.fromhex(document['state_hex'][2:]);require(N.sha(raw)==document['state_sha256'],'Actual saved-state hash')
  require(document['normal_build']==N.P.DEFAULT_BUILD_PROFILE and document['exact_source_only'] and document['no_slot_reinterpretation'],'Same source exact state only')
  self.guard();head=self.call('eth_getBlockByNumber',['latest',False]);expected=document['anchor']
  require(all(head[k]==expected[k] for k in ('number','hash','timestamp','stateRoot')),'Exact original state/header continuation')
  self.loaded_document=document['state_sha256'];self.phase='setup';self.guard()

# Preserve the original reviewed start/ownership/limits verbatim except adding
# the exact source-bound CLI state file. No HTTP body-size setting is widened.
_start=textwrap.dedent(inspect.getsource(N.M.Node.__enter__))
_needle="command=[str(self.binary),"
require(_start.count(_needle)==1,'Single reviewed start construction')
_start=_start.replace(_needle,"command=[str(self.binary),'--load-state',str(self.snapshot_path),'--timestamp',str(self.restored_timestamp),",1)
require(_start.count("'--init',str(self.folder/'genesis.json'),")==1,'Exact init removal')
_start=_start.replace("'--init',str(self.folder/'genesis.json'),",'')
_start=_start.replace('stderr=subprocess.DEVNULL',"stderr=(self.folder/'startup-stderr.raw').open('xb')")
_ns=dict(vars(N.M));exec(compile(_start,'<Q03_exact_snapshot_start>','exec'),_ns)
Node.__enter__=_ns['__enter__']
_mutate=textwrap.dedent(inspect.getsource(N.OwnedNode.mutate))
_mutate=_mutate.replace("params==[SENDER]","params in ([SENDER],[ENTRANT])").replace("params[0]['from']==SENDER","params[0]['from'] in (SENDER,ENTRANT)")
_mutns=dict(vars(N));_mutns['ENTRANT']=ENTRANT;exec(compile(_mutate,'<Q03_two_fixed_disposable_senders>','exec'),_mutns);Node.mutate=_mutns['mutate']

class Fixture(N.NativeF6Fixture):
 def __init__(self,*args):super().__init__(*args);self.sender=N.SENDER
 def restore(self,source_folder,state_name='PREPOPULATION_STATE.json'):
  require(not self.output.exists(),'Exclusive continuation output');self.output.mkdir();self.created=True
  self.artifacts=N.P.Artifacts(build_profile=N.P.DEFAULT_BUILD_PROFILE)
  context=json.loads((source_folder/'CONTINUATION_CONTEXT.json').read_bytes());state=json.loads((source_folder/state_name).read_bytes())
  require(context['normal_build']==self.artifacts.profile and context['source_sha256']==self.artifacts.source_pins,'Unchanged admitted normal source')
  self.contracts=dict(context['contracts']);self.runtime_pins=dict(context['runtime_pins']);self.initial=context['original_genesis'];self.sale_end=context['sale_end']
  self.node=Node(N.ANVIL,self.output/'node',self.initial)
  raw=bytes.fromhex(state['state_hex'][2:]);require(N.sha(raw)==state['state_sha256'],'Snapshot before CLI')
  decoded=json.loads(gzip.decompress(raw));before_components={k:N.sha(N.P.canonical(v))for k,v in decoded.items()}
  # Pinned Anvil appends a startup0 row on each same-state restore. Its loader
  # chooses the LAST numeric0 record. Reorder ONLY those authentic records so
  # the header cryptographically linked by original block1 is last; no record,
  # account, slot, historical frame or transaction is removed or manufactured.
  proof_path=R/'evidence/wallet-concurrency-20261202/verify/build_source10_maximum_manifest_r10.py'
  proofspec=importlib.util.spec_from_file_location('q03_exact_RLP_header',proof_path);proofmod=importlib.util.module_from_spec(proofspec);proofspec.loader.exec_module(proofmod)
  number=lambda v:int(v,16)if isinstance(v,str)else v
  block1=[row for row in decoded['blocks']if number(row['header']['number'])==1]
  require(len(block1)==1,'Single authentic creation ancestry block1')
  expected_genesis=block1[0]['header']['parentHash']
  original_process=json.loads((B/'preflight-002/node/process.json').read_bytes())
  original_create=json.loads((B/'preflight-002/construction/01-create-access.json').read_bytes())
  require(expected_genesis==original_process['genesis_hash'],'Original actual construction genesis identity')
  positives={number(row['header']['number']):row for row in decoded['blocks']if number(row['header']['number'])>0}
  require(len(positives)==sum(number(row['header']['number'])>0 for row in decoded['blocks']),'Positive block numbers unique')
  require(set(positives)==set(range(1,number(state['anchor']['number'])+1)),'Complete contiguous actual parent ancestry')
  parent=expected_genesis
  for height,row in sorted(positives.items()):
   require(row['header']['parentHash']==parent,'Every original parent hash linked')
   parent=proofmod.header_hash(row['header'],N.keccak256)
   if height==1:require(parent==original_create['receipt']['blockHash'],'Actual first normal CREATE receipt ancestry')
  final=positives[number(state['anchor']['number'])]['header']
  require(parent==state['anchor']['hash']and all(final[k]==state['anchor'][k]for k in ('number','timestamp','stateRoot')),'Final RLP header/root/time exactly captured')
  zero_slots=[i for i,row in enumerate(decoded['blocks'])if number(row['header']['number'])==0]
  zeros=[decoded['blocks'][i]for i in zero_slots]
  matches=[i for i,row in enumerate(zeros)if proofmod.header_hash(row['header'],N.keccak256)==expected_genesis]
  require(len(matches)==1,'Single exact RLP-authenticated numeric genesis')
  permutation=[i for i in range(len(zeros))if i!=matches[0]]+[matches[0]]
  for slot,i in zip(zero_slots,permutation):decoded['blocks'][slot]=zeros[i]
  after_components={k:N.sha(N.P.canonical(v))for k,v in decoded.items()}
  require(all(before_components[k]==after_components[k]for k in decoded if k!='blocks'),'All nonblock snapshot components byte-exact')
  save(self.output/'SNAPSHOT_DERIVATION.json',{'schema':1,'original_state_sha256':state['state_sha256'],'header_RLP_checker_sha256':sha(proof_path),'authenticated_genesis':expected_genesis,'zero_record_count':len(zeros),'zero_slot_permutation':permutation,'all_records_retained':True,'non_block_components_unchanged':True,'all_positive_RLP_headers_and_parent_links_verified':True,'original_construction_genesis_and_first_CREATE_receipt_verified':True,'before_component_sha256':before_components,'after_component_sha256':after_components})
  self.node.snapshot_path=self.output/'EXACT_CLI_SNAPSHOT.json';self.node.snapshot_path.write_bytes(N.P.canonical(decoded));self.node.restored_timestamp=int(state['anchor']['timestamp'],16)
  self.node.__enter__();self.rpc=self.node
  self.node.load_exact(state)
  for role,target in self.contracts.items():
   code=self.rpc.call('eth_getCode',[target,'latest']);require(N.bytes_hash(bytes.fromhex(code[2:]))==self.runtime_pins[role],'Continued own runtime '+role)
   self.node.code_pins[target]=code
  self.node.guard();require(self.read('access','isSealed()')==[1] and self.read('access','bootstrap()')==[0],'Real Access seal preserved')
  require(self.read('pools','isNativePool(bytes32)',N.POOL)==[1],'Real native registry admission preserved')
  self.ids=context.get('ids',[]);self.royalty_tokens=context.get('royalty_tokens',[])
  self.bucket=context.get('bucket');self.extra=context.get('extra',{})
  if self.ids and 'seeded_shares'not in self.extra:
   for row in json.loads((source_folder/'setup-transactions.json').read_bytes()):
    if row['label'].startswith('configure:activation_entry:executeReviewed'):shares_event(self,row)
  save(self.output/'RESTORE.json',{'schema':1,'original_state_file_sha256':sha(source_folder/state_name),'original_context_sha256':sha(source_folder/'CONTINUATION_CONTEXT.json'),'actual_state_sha256':state['state_sha256'],'same_source':True,'same_header':True,'same_runtime_pins':True,'new_owned_PID':self.node.proc.pid,'existing_node_contacted':False,'public_transactions':0})
  return self
 def send_as(self,sender,*args,**kwargs):
  require(sender in (N.SENDER,ENTRANT),'Only the two fixed disposable fixture EOAs')
  prior=self.sender;self.sender=sender
  try:return self.send(*args,**kwargs)
  finally:self.sender=prior
 def checkpoint(self,name):
  self.artifacts.check_sources();self.export_state(name)
  save(self.output/'CONTINUATION_CONTEXT.json',{'contracts':self.contracts,'runtime_pins':self.runtime_pins,'sale_end':self.sale_end,'original_genesis':self.initial,'normal_build':self.artifacts.profile,'source_sha256':self.artifacts.source_pins,'public_transactions':0,'ids':self.ids,'royalty_tokens':self.royalty_tokens,'bucket':self.bucket,'extra':self.extra})
 def add_artifact(self,role,path,contract=None,args=()):
  a=json.loads(Path(path).read_bytes());a=a[contract] if contract else a
  obj=a['evm']['bytecode']['object'] if 'evm'in a else a['bytecode']['object'] if 'bytecode'in a else a['creation']
  row=self.send('helper:'+role,None,'0x'+obj.removeprefix('0x')+''.join(N.word(v)for v in args),creation=True)
  target=row['receipt']['contractAddress'].lower();self.contracts[role]=target;self.runtime_pins[role]=self.codehash(target)
  return target
 def head(self):return self.rpc.call('eth_getBlockByNumber',['latest',False])
 def advance(self,timestamp):
  require(timestamp>int(self.head()['timestamp'],16),'Strictly forward new local timestamp')
  self.node.mutate('evm_setNextBlockTimestamp',[timestamp]);self.node.mutate('evm_mine',[])
 def feeds(self):
  for role,price in (('eth',2000*N.UNIT),('zzz',N.UNIT)):
   for suffix in ('a','b'):self.configure(role+'_feed_'+suffix,'set(int256,uint256,uint256)',price,int(self.head()['timestamp'],16),int(self.head()['timestamp'],16))
 def native_market(self):return self.read('state_view','getSlot0(bytes32)',N.POOL)
 def assert_prefix(self,count):
  require(self.read('nft','mintedCount()')==[1000] and self.read('royalties','activationCount()')==[count] and self.read('membership','totalEligible()')==[count],'Genuine full population count')
  require(self.read('access','paused()')==[0] and self.read('migration_budget','emergencyActive()')==[0],'No emergency/paused bypass')
 def entry(self,ordinal,asset,growth=False):
  identifier=self.ids[ordinal-1];now=int(self.head()['timestamp'],16)
  amount=55*10**15 if asset==N.ZERO else 110*N.UNIT
  fingerprint=self.read('protocol_policy','entryFingerprint()')[0]
  return self.configure('activation_entry','executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)',identifier,N.POOL,asset,amount,1,now+600,int(growth),300,fingerprint,value=amount if asset==N.ZERO else 0,cap=N.CAP,padding=2000)
 def stage_stop(self,error=None):
  if self.node and (self.node.folder/'cleanup.json').exists():
   save(self.output/'STOP.json',{'owned_node_stopped':self.node.proc.poll()is not None,'owned_PID':self.node.proc.pid,'existing_services_targeted':False,'pending':self.node.pending});return
  self.__exit__(type(error) if error else None,error,None)
  if self.node and self.node.proc:save(self.output/'STOP.json',{'owned_node_stopped':self.node.proc.poll()is not None,'owned_PID':self.node.proc.pid,'existing_services_targeted':False,'pending':self.node.pending})

def preparation(f):
 require(f.read('nft','mintedCount()')==[0] and f.read('nft','nextToFinalize()')==[1],'Before mint preparation only')
 actor=f.add_artifact('external_actor',B/'actor-compile-001/ACTOR_ARTIFACT.json')
 f.configure('external_actor','configure(uint24,int24)',10020,200)
 # Explicit synthetic outside actor capital:1M L full range needs~44.7M ZZZ
 # and22,361 ETH. This changes neither price nor a protocol funding/guard limit.
 L=1_000_000*N.UNIT;sqrt=f.native_market()[0];Q96=1<<96
 lower,upper=-887200,887200
 max_eth=((L*Q96+sqrt-1)//sqrt)+10**15;max_zzz=((L*sqrt+Q96-1)//Q96)+10**18
 require(max_zzz<50_000_000*N.UNIT and max_eth<25_000*N.UNIT,'Explicit finite external actor budget')
 before=f.native_market();f.configure('zzz','approve(address,uint256)',actor,max_zzz)
 tx=f.configure('external_actor','provide(uint128,int24,int24,uint256,uint256)',L,lower,upper,max_eth,max_zzz,value=max_eth)
 after=f.native_market();require(before==after,'Adding external depth does not change slot0')
 f.extra['outside_depth']={'liquidity_added':str(L),'lower':lower,'upper':upper,'maximum_ETH':str(max_eth),'maximum_ZZZ':str(max_zzz),'actual_receipt':tx['receipt']['transactionHash'],'synthetic_fixture_capital_not_market_qualification':True}
 f.configure('zzz','approve(address,uint256)',f.contracts['activation_entry'],2**256-1)

# Unchanged simulation/estimate/ceil-padding/intent/nonce/receipt behavior, with
# the selected sender restricted to the two fixed local fixture accounts above.
_send=textwrap.dedent(inspect.getsource(N.NativeF6Fixture.send))
import re
_send=re.sub(r'\bSENDER\b','self.sender',_send)
_sendns=dict(vars(N));exec(compile(_send,'<Q03_exact_reviewed_two_sender_submission>','exec'),_sendns);Fixture.send=_sendns['send']

def mint_population(f):
 require(f.read('nft','mintedCount()')==[0],'Fresh genuine mint population')
 artifact=B/'vrf-compile-001/VRF_ARTIFACT.json'
 require(artifact.is_file(),'Reviewed controlled batch VRF artifact required')
 vrf=f.add_artifact('batch_vrf',artifact,args=(f.contracts['nft'],))
 f.configure('protocol_policy','rotateRandomness(address,bytes32,bytes32,uint256,uint16,uint32,bool,bytes32)',vrf,f.runtime_pins['batch_vrf'],1,1,3,500000,0,REVIEW)
 f.send('explicit fixture entrant native funding',ENTRANT,'0x',value=1000*N.UNIT)
 f.configure('zzz','transfer(address,uint256)',ENTRANT,10000*N.UNIT)
 f.node.mutate('anvil_impersonateAccount',[ENTRANT])
 for _ in range(99):f.configure('seadrop','mintPublic(address,address,address,uint256)',f.contracts['nft'],N.FEE,N.ZERO,10,value=5*10**17,cap=N.CAP)
 f.configure('seadrop','mintPublic(address,address,address,uint256)',f.contracts['nft'],N.FEE,N.ZERO,9,value=45*10**16,cap=N.CAP)
 f.send_as(ENTRANT,'entrant self-paid public mint','seadrop',N.encode('mintPublic(address,address,address,uint256)',f.contracts['nft'],N.FEE,N.ZERO,1),value=5*10**16,cap=N.CAP)
 require(f.read('nft','mintedCount()')==[1000],'Actual1000 mint2+SeaDrop mints')
 for first in range(1,1001,25):
  f.configure('batch_vrf','finalizeRange(address,uint256,uint256)',f.contracts['nft'],first,min(first+24,1000),cap=N.CAP)
 f.ids=[f.read('nft','tokenAtOrdinal(uint256)',i)[0]for i in range(1,1001)]
 require(len(set(f.ids))==1000 and f.read('nft','nextToFinalize()')==[1001] and all(f.read('nft','rarityRemaining(uint256)',i)==[0]for i in range(3)),'All1000 actual ordered traits finalized')
 require(f.read('nft','ownerOf(uint256)',f.ids[-1])==[int(ENTRANT,16)] and f.read('seadrop_mint','lifetimeMinted(address)',ENTRANT)==[1] and f.read('seadrop_mint','lifetimeMinted(address)',N.SENDER)==[999],'Distinct actual incumbent and self-paid entrant owners')
 f.extra.update({'actual_minted':1000,'actual_finalized':1000,'entrant':ENTRANT,'controlled_VRF_batch':True,'bulk_setup_allowance_only':True})
 print(json.dumps({'stage':'actual1000minted_finalized','RPC_records':len(f.node.records)}),flush=True)

def register_currencies(f):
 require(f.read('royalties','activationCount()')==[8] and not f.royalty_tokens,'Exact late8 enrollment boundary')
 f.configure('nft','increaseRoyaltyAssetCapacity(uint8,bytes32)',64,REVIEW)
 path=R/'cache-activation-q03-20261202/producer-003/test-out/MaximumWorkload20261119.t.sol/MaximumWorkloadCurrency20261119.json'
 obj=json.loads(path.read_bytes());metadata=obj['metadata'];metadata=json.loads(metadata)if isinstance(metadata,str)else metadata
 for rel,row in metadata['sources'].items():require(N.bytes_hash((R/rel).read_text(encoding='utf-8').encode())==row['keccak256'],'Current slow-token source closure '+rel)
 for i in range(64):
  target=f.add_artifact('currency_'+str(i),path);f.configure('nft','addRoyaltyAsset(address)',target);f.royalty_tokens.append(target)
 require(f.read('royalties','assetCount()')==[65],'65 actual admitted exact currencies')
 f.extra['slow_currency_artifact_sha256']=sha(path)

def shares_event(f,row):
 require(row['receipt']['status']=='0x1' and row['transaction']['to'].lower()==f.contracts['activation_entry'],'Authenticated actual Entry receipt')
 topic='0x'+N.keccak256(b'SharesAdded(uint256,uint256,uint256,uint256)').hex()
 logs=[v for v in row['receipt']['logs']if v['address'].lower()==f.contracts['vault']and v['topics'][0]==topic]
 require(len(logs)==1 and len(logs[0]['topics'])==3,'Exactly one actual canonical Vault SharesAdded')
 log=logs[0];identifier=int(log['topics'][1],16);ordinal=f.ids.index(identifier)+1;values=N.words(log['data'])
 require(len(values)==2 and values[0]>0 and values[1]>0 and ordinal!=1000,'Genuine incumbent issuance event')
 expected=f.extra.setdefault('seeded_shares',['0']*1000);require(expected[ordinal-1]=='0','No duplicated incumbent activation issuance')
 expected[ordinal-1]=str(values[0]);f.extra.setdefault('seeded_shares_receipt_hashes',{})[str(ordinal)]=N.sha(N.P.canonical(row))

def population_chunk(f,end):
 start=f.read('royalties','activationCount()')[0]
 require(0<=start<end<=999,'Strict forward real Entry activation chunk')
 if not f.ids:mint_population(f)
 target_sqrt=math.isqrt(2000*(1<<192));counts=f.extra.get('arrival_asset_counts',{'ETH':0,'ZZZ':0})
 for activation in range(start+1,end+1):
  if len(f.node.records)>=80000:
   end=activation-1;print(json.dumps({'stage':'bounded_chunk_ended_before100kRPC','active':end,'requested_end':end,'RPC_records':len(f.node.records)}),flush=True);break
  ordinal=1000-activation;asset=N.P.NATIVE['zzz']if f.native_market()[0]<target_sqrt else N.ZERO
  shares_event(f,f.entry(ordinal,asset));counts['ETH'if asset==N.ZERO else'ZZZ']+=1
  if activation==8:register_currencies(f)
  if activation%100==0 or activation==end:print(json.dumps({'stage':'genuine_entry_population','active':activation,'RPC_records':len(f.node.records),'ETH':counts['ETH'],'ZZZ':counts['ZZZ']}),flush=True)
 f.bucket=f.read('vault','nftBucket(uint256)',f.ids[0])[0]if end==999 else f.read('vault','nftBucket(uint256)',f.ids[998])[0]
 f.extra['arrival_asset_counts']=counts;f.extra['active']=end
 f.assert_prefix(end);require(int(f.head()['timestamp'],16)<f.sale_end,'Population remains before scheduled sale end')
 f.checkpoint('POPULATION_STATE.json');return end

def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--phase',choices=['prepare','population'],required=True);p.add_argument('--output',required=True);p.add_argument('--source');p.add_argument('--end',type=int);a=p.parse_args()
 f=Fixture(B/a.output)
 try:
  if a.phase=='prepare':
   f.restore(B/'preflight-002');preparation(f);f.checkpoint('PREPARED_STATE.json');save(f.output/'RESULT.json',{'complete':True,'stage':'native_external_depth_prepared','minted':0,'active':0,'same_real39_graph':True});print(json.dumps({'stage':'native_external_depth_prepared','minted':0,'active':0}),flush=True)
  else:
   require(a.source and a.end,'Explicit previous completed source/end required');source=B/a.source
   state='PREPARED_STATE.json'if (source/'PREPARED_STATE.json').exists()else'POPULATION_STATE.json'if(source/'POPULATION_STATE.json').exists()else'FAILURE_STATE.json'
   f.restore(source,state);actual_end=population_chunk(f,a.end);save(f.output/'RESULT.json',{'complete':True,'stage':'actual_population_chunk','active':actual_end,'requested_end':a.end,'minted':1000,'same_real39_graph':True,'RPC_records':len(f.node.records)})
 except BaseException as e:
  if f.output.exists()and not(f.output/'FAILURE.json').exists():save(f.output/'FAILURE.json',{'error_type':type(e).__name__,'message':str(e),'completed_setup_transactions':len(f.receipts),'no_automatic_retry':True})
  try:f.checkpoint('FAILURE_STATE.json')
  except BaseException:pass
  raise
 finally:f.stage_stop(sys.exc_info()[1])
if __name__=='__main__':main()
