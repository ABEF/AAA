"""Closed stopped-lab evidence curation: no RPC, writes or operating-input export."""
import argparse,collections,hashlib,json,os,re,stat,subprocess
from pathlib import Path
L=Path('/opt/popl-ubuntu-backup-recovery-20261126-c814/wallet-reader-maximum-r10-20261202-c859')
C='55cd6806b0a72dc79dfff0290faca20a3b6f5f834e45496f0eebfaecf6bb889f'
G='b00db552d176b0e91401bafddb95e3f7f13d4f4c6c562d02cc5b6c7cd7eac540'
FULL='f0a9414d79755123cbdeafae651e44d5c568b4113bd65e6378cfb95de26e3b05'
sha=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda v:(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def need(v,r):
 if not v:raise ValueError(r)
def raw(path,maximum=1048576):
 p=L/path;s=p.lstat()
 need(p.resolve().is_relative_to(L.resolve())and stat.S_ISREG(s.st_mode)and s.st_uid in(0,65534)and
      s.st_nlink==1 and not s.st_mode&0o022 and s.st_size<=maximum,'closed bounded stable artifact')
 with p.open('rb')as f:b=f.read(maximum+1)
 need(len(b)==s.st_size and p.stat().st_mtime_ns==s.st_mtime_ns,'stable stopped artifact')
 return b
def obj(path,maximum=1048576):return json.loads(raw(path,maximum))
def unit(suffix):
 name='popl-wallet-reader-maximum-r10-20261202-c859-'+suffix+'.service'
 p=subprocess.run(['/usr/bin/systemctl','show',name,'--no-pager','--property=Id,LoadState,MainPID,ActiveState,InvocationID,RootDirectory,User,ExecMainCode,ExecMainStatus'],
      stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=3)
 need(p.returncode in(0,1,4)and len(p.stdout)+len(p.stderr)<=16384,'bounded unit metadata')
 v=dict(row.split('=',1)for row in p.stdout.decode().splitlines()if'='in row)
 need(v.get('Id')==name and v.get('MainPID','0')=='0','every owned process must already be stopped')
 return {'Id':name,'LoadState':v.get('LoadState'),'ActiveState':v.get('ActiveState'),'MainPID':0,
   'original_OS_exit_status_available':v.get('LoadState')!='not-found',
   'ExecMainCode':v.get('ExecMainCode')if v.get('LoadState')!='not-found'else None,
   'ExecMainStatus':v.get('ExecMainStatus')if v.get('LoadState')!='not-found'else None}
def stopped():return {s:unit(s)for s in('node','catchup','full','api-full','proxy-full')}
def decimal(v):
 need(type(v)is str and re.fullmatch('0|[1-9][0-9]{0,255}',v),'whole raw unit string');return v
def main(section):
 need(os.geteuid()==0,'stopped metadata curation only');before=stopped();files={}
 def record(path,maximum=1048576):
  b=raw(path,maximum);files[path]={'bytes':len(b),'sha256':sha(b)};return json.loads(b)
 lab=record('control/LAB_ID.json');gate=record('control/READ_GATE_001.json');plan=record('root/inputs/READ_PLAN.json')
 need(lab['controller_sha256']==gate['controller_sha256']==C and gate['complete']is True and
      gate['all1000_rights_verified']is True and plan['generation_sha256']==G,'actual source-bound full namespace')
 generation=record('root/inputs/SOURCE_GENERATION_R10.json');need(files['root/inputs/SOURCE_GENERATION_R10.json']['sha256']==G,'source generation')
 sources={**generation['source_files'],**generation['runtime_additional_files']}
 need(len(sources)==129 and len(generation['website_files'])==26,'closed current source scope')
 for folder,pins in(('source-next',sources),('source-website',generation['website_files'])):
  for name,digest in pins.items():need(sha(raw('root/'+folder+'/'+name))==digest,'actual unchanged source')
 reuse={}
 for label in('REUSE','REUSE_SERVING','REUSE_MICRO'):
  proof=record('control/'+label+'_RESULT.json');inventory=record('control/'+label+'_INVENTORY.json')
  need(proof['complete']is True and proof['inventory_sha256']==files['control/'+label+'_INVENTORY.json']['sha256'],'exact reused evidence inventory')
  reuse[label]={'inventory_sha256':proof['inventory_sha256'],'result_sha256':files['control/'+label+'_RESULT.json']['sha256'],
      'completed_phases_rerun':False,'old_heads_or_caughtup_database_reused':False}
 need(reuse['REUSE']['inventory_sha256']=='78cbc9bd30f2aa787bf28eb303b84f0d6023baaf99c3dfeabffb3f6cee7a311b'and
      reuse['REUSE_SERVING']['inventory_sha256']=='2bfb4e01ea8d2ba1b4c328b13f171184283de390c29f79ceca2a7e448830bf04'and
      reuse['REUSE_MICRO']['inventory_sha256']=='33f48af7a93cbbe041922e7350f5f2c300fe88eb7bbbc04fbb94cca8278c079c','external reused provenance')
 result=record('root/work/full-001/RESULT.json');need(files['root/work/full-001/RESULT.json']['sha256']==FULL,'external actual full result')
 need(result['complete']is True and result['API_GETs']==35 and result['RPCs']==1181 and result['NFTs']==1000 and
      result['descriptors']==66 and result['cards']==8 and result['full_window_seconds']==86400 and
      0<result['elapsed_ms']<120000 and 0<=result['final_snapshot_age_ms']<120000 and
      result['source_generation_sha256']==G and result['signing_or_submission']is False and
      result['existing_environment_adoption']is False and result['production_approved']is False,'actual full acceptance')
 pins=record('root/work/full-pins-001.json');need(files['root/work/full-pins-001.json']['sha256']==result['source_pins_sha256'],'actual full source pins')
 for name,key in(('source10_maximum_journey_r10.mjs','journey_script_sha256'),('maximum_raw_proofs_r10.mjs','proof_module_sha256'),('maximum_capture.mjs','capture_module_sha256')):
  need(sha(raw('root/tools/'+name,65536))==pins[key],'actual journey proof capture source')
 requests=record('root/work/full-001/REQUESTS.json');need(type(requests)is list and len(requests)==35+1181,'complete actual request inventory')
 request_rows=[];counts=collections.Counter();rpc=collections.Counter();owner='0x[0-9a-f]{40}';number='(?:0|[1-9][0-9]*)'
 for row in requests:
  need(row['status']==200 and type(row['started_ms'])in(int,float)and 0<=row['started_ms']<120000,'every measured reply200 within deadline')
  if row['kind']=='RPC':
   need(row['method']in('eth_chainId','eth_blockNumber','eth_getBlockByNumber','eth_getCode','eth_call','eth_getBalance'),'read-only observed RPC');rpc[row['method']]+=1;continue
  need(row['kind']=='API','closed request kind');path=row['path'];kind=None
  if path=='/api/v1/protocol':kind='protocol'
  elif re.fullmatch('/api/v1/wallets/'+owner+'/summary-all/'+number,path):kind='complete_summary'
  elif re.fullmatch('/api/v1/wallets/'+owner+'/aggregate/'+number+'/'+number,path):kind='earnings_page'
  elif re.fullmatch('/api/v1/nfts/'+number+'/at/'+number+'/0x[0-9a-f]{64}',path):kind='card_detail'
  elif re.fullmatch('/api/v1/nfts/'+number+'/earnings/at/'+number+'/0x[0-9a-f]{64}',path):kind='card_history'
  need(kind is not None,'exact allowed measured route');counts[kind]+=1
  request_rows.append({'ordinal':len(request_rows)+1,'kind':kind,'status':200,'started_ms':row['started_ms'],
        'headers_elapsed_ms':row['headers_elapsed_ms'],'wire_content_length':row.get('wire_content_length')})
 need(counts=={'protocol':1,'complete_summary':1,'earnings_page':17,'card_detail':8,'card_history':8},'exact35GET composition')
 job=record('root/work/job-full-001/RESULT.json');capture=record('root/work/job-full-001/CAPTURE.json')
 need(job['complete']is True and job['exit_code']==0 and job['consumer_result_sha256']==FULL and
      capture['complete']is True and capture['truncated']is False,'actual child/result completion')
 for label in('stdout','stderr'):
  body=raw('root/work/job-full-001/'+label+'.raw');need(len(body)==capture[label+'_bytes']and sha(body)==capture[label+'_sha256'],'complete bounded child capture')
 index=record('root/work/full-001/PAYLOAD.json');need(index['schema']==2 and index['complete']is True and
    index['kind']=='lossless_bounded_wallet_and_eight_card_parts'and index['all_original_fields_preserved']is True and
    index['all_array_and_object_order_preserved']is True and index['per_file_max_bytes']==1048576 and
    index['original_compact_sha256']==index['reconstructed_compact_sha256']==result['evidence_capture']['original_compact_sha256']and
    len(index['parts'])==index['part_count']<=512 and index['total_part_bytes']<=64*1048576,'actual lossless bounded payload capture')
 parts={};total=0
 for row in index['parts']:
  need(re.fullmatch('PAYLOAD_[A-Za-z0-9_]+_[0-9]{3}\\.json',row['name'])and row['name']not in parts,'closed unique payload part')
  b=raw('root/work/full-001/'+row['name']);need(len(b)==row['bytes']and sha(b)==row['sha256'],'exact captured part')
  parts[row['name']]=json.loads(b);total+=len(b)
 need(total==index['total_part_bytes'],'all capture bytes accounted')
 seen=set();nodes=0
 def unpack(node,depth=0):
  nonlocal nodes
  nodes+=1;need(nodes<=4096 and depth<=32,'bounded capture tree')
  if node['type']=='file':
   name=node['name'];need(name in parts and name not in seen,'closed exactly-once capture leaf');seen.add(name);return parts[name]
  if node['type']=='object':
   need(len(node['keys'])==len(node['values'])and len(set(node['keys']))==len(node['keys']),'closed capture object')
   return {k:unpack(v,depth+1)for k,v in zip(node['keys'],node['values'])}
  if node['type']=='array_items':return [unpack(v,depth+1)for v in node['items']]
  if node['type']=='array_chunks':
   value=[item for child in node['chunks']for item in unpack(child,depth+1)];need(len(value)==node['length'],'capture array length');return value
  if node['type']=='string_chunks':
   value=''.join(unpack(v,depth+1)for v in node['chunks']);need(len(value)==node['length'],'capture string length');return value
  raise ValueError('unknown capture node')
 wallet=unpack(index['wallet_tree']);cards=[unpack(v)for v in index['card_trees']]
 need(set(parts)==seen and len(cards)==8,'complete capture leaf and card inventory')
 financials=wallet['financials'];earnings=financials['earnings'];manifest=record('root/work/manifest-001/MANIFEST.json',2*1048576)
 descriptors={row['address']:row for row in manifest['reward_assets']};ordered=sorted(descriptors);position={asset:n for n,asset in enumerate(ordered)}
 need(len(ordered)==66 and len(financials['inventory']['token_ids'])==1000 and financials['inventory']['complete']is True,'complete captured wallet')
 descriptor_table=[{'index':n,'decimals':descriptors[asset]['decimals'],'descriptor_sha256':sha(enc(descriptors[asset]))}for n,asset in enumerate(ordered)]
 def vector(rows):
  need(len(rows)==66 and {v['asset']for v in rows}==set(ordered),'full raw currency vector')
  values=[[position[v['asset']],*[decimal(v[k+'_raw'])for k in('lp_individual','lp_collective','royalties')]]for v in rows]
  return sorted(values)
 wallet_vectors={period:vector(earnings[period])for period in('all_time','last_24h')}
 card_vectors=[]
 for card in cards:
  card_vectors.append({'token_id':decimal(card['token_id']),'raw_earnings':{p:vector(card['earnings'][p])for p in('all_time','last_24h')}})
 independent=result['independent_final_current_proof']
 need(independent['complete']is True and independent['complete_summary']=={'complete':True,'verified_NFTs':1000}and
      independent['full_window_seconds']==86400 and len(independent['cards'])==8 and
      all(v['all66_currencies']is True and v['all_time_and_full24h']is True and v['own_NFT_LP_value_rechecked']is True for v in independent['cards']),
      'all independent current and historical assertions completed')
 head=record('control/FRESH_HEAD_1.json');catchup=record('root/work/job-catchup-001/RESULT.json')
 need(head['complete']is True and head['stateRoot_unchanged']is True and head['account_transactions']==0 and
      catchup['complete']is True and catchup['current_head']==head['after_header']and
      result['anchor']['block_hash']==head['after_header']['hash'],'actual new full anchor and committed history')
 readiness={}
 for role in('api','proxy'):
  for moment in('start','consumer'):
   path='control/READINESS_'+role+'_full_'+moment+'.json';v=record(path)
   need(v['complete']is True and v['listener_query']=='kernel_filtered_ss'and v['HTTP_calls']==v['RPC_calls']==0,'actual exact-port readiness')
   readiness[role+'_'+moment]={k:v[k]for k in('elapsed_seconds','attempts','loopback_port','listener_query','listener_query_output_limit_bytes')}
 after=stopped();need(all(v['MainPID']==0 for v in after.values()),'no owned process after curation')
 common={'schema':1,'complete':True,'actual_full_result_sha256':FULL,'source_generation_sha256':G,
   'section':section,'raw_DTO_parts_or_operating_inputs_exported':False,'RPC_calls':0,'remote_files_written':0}
 if section!='summary':
  common.update(descriptor_table=descriptor_table,raw_unit_columns=['descriptor_index','lp_individual_raw','lp_collective_raw','royalties_raw'],
    cards=card_vectors[:4]if section=='cards-a'else card_vectors[4:],
    scope='Selected complete raw-unit vectors from the verified lossless capture; addresses/configuration omitted; synthetic isolated fixture.')
 else:
  common.update(actual_metrics={k:result[k]for k in('API_GETs','RPCs','NFTs','descriptors','cards','full_window_seconds','consumer_completed_ms','elapsed_ms','final_snapshot_age_ms')},
   scope=result['scope'],anchor=result['anchor'],request_kinds=dict(counts),API_requests=request_rows,readonly_client_and_independent_RPC_methods=dict(rpc),
   independent_final_current_proof=independent,capture={k:index[k]for k in('schema','kind','part_count','total_part_bytes','original_compact_bytes','original_compact_sha256','reconstructed_compact_sha256','all_original_fields_preserved','all_array_and_object_order_preserved','per_file_max_bytes')},
   descriptor_table=descriptor_table,raw_unit_columns=['descriptor_index','lp_individual_raw','lp_collective_raw','royalties_raw'],wallet_raw_earnings=wallet_vectors,
   LP_USD_18=decimal(financials['totals']['lp_usd_18']),claimable_ETH_wei=decimal(financials['totals']['claimable_eth_wei']),
   exact_reuse=reuse,readiness=readiness,stopped_units_before=before,stopped_units_after=after,files=files,
   production_approved=False,existing_environments_adopted=False,public_transactions=0,
   limitations=['Synthetic depth and controlled correlated feeds/VRF; one actual NFT owner; finite normal F6 original history.',
     'Does not qualify real provider/market/fees, lineage, four concurrent worst-case requests, sustained operation or service/site adoption.',
     'Historical immutable checkpoint/literal prefix and passed micro forecast were explicitly reused; every full final live proof ran at the new anchor.',
     'Reported1181 RPCs are consumer/independent calls, not the backend provider total. Raw monetary vectors retain original units and descriptor decimals.'])
 output=enc(common);need(len(output)<=65536,'bounded sanitized export');print(output.decode(),end='')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('section',choices=('summary','cards-a','cards-b'));main(p.parse_args().section)
