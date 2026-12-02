"""Closed normal four-worker rehearsal, reusing completed R11 checkpoint files."""

def unit_name(suffix):return 'popl-wallet-reader-r11-concurrency-20261202-c862-'+suffix+'.service'

def plan_for_node():
 node=read(LAB/'root/inputs/NODE_READER_ID.json',65536)
 plan=dict(READ_PLAN_CONSTANTS,node_reader_identity_sha256=sha(node),tool_pins=TOOL_PINS,total_empty_head_limit=12)
 plan['original_income_fixture_manifest_sha256']=plan['fixture_manifest_sha256']
 plan['fixture_manifest_sha256']=sha(read(LAB/'root/inputs/FIXTURE_MANIFEST.json',1048576))
 plan['fixture_metadata_derivation_sha256']=sha(read(LAB/'root/inputs/FIXTURE_METADATA_DERIVATION.json',1048576))
 write(LAB/'root/inputs/READ_PLAN.json',enc(plan));return sha(enc(plan))

def stage_tools(root):
 for name,body in TOOLS.items():
  need(sha(body)==TOOL_PINS[name],'exact reviewed public tool')
  write(root/'inputs'/name,body)
  write(root/'inputs'/('PUBLIC_TOOL_PIN_'+name+'.json'),enc({'name':name,'sha256':sha(body),'bytes':len(body)}))
  if name=='read_inputs_r11.py':write(root/'reader-tools'/name,body)

def admitted():
 node=checknode();gate=json.loads(read(LAB/'control/READ_GATE_001.json',1048576))
 need(gate['complete']is True and gate['controller_sha256']==ACTIVE_SHA and gate['node_invocation_id']==node['InvocationID'],'actual restored rights gate')
 return node

def derive_reference():
 lab();need(not(LAB/'control/NODE_ID.json').exists(),'reference before node start')
 body=TOOLS['collect_full_c859.py'];need(sha(body)=='4dcfbeb695485bcf798f8b2fdd229220bb904190149f3718acd62346e0cfdf32','reviewed original reference curator')
 import contextlib
 output=io.StringIO();namespace={'__name__':'retained_C859_reference'}
 exec(compile(body,'<reviewed_C859_reference>','exec'),namespace)
 with contextlib.redirect_stdout(output):namespace['main']('summary')
 raw=output.getvalue().encode();need(len(raw)<=65536,'bounded retained reference')
 value=json.loads(raw);need(value['actual_full_result_sha256']=='f0a9414d79755123cbdeafae651e44d5c568b4113bd65e6378cfb95de26e3b05'and value['complete']is True,'original qualified reference')
 selected={k:value[k]for k in('schema','complete','actual_full_result_sha256','source_generation_sha256','anchor','descriptor_table','wallet_raw_earnings','LP_USD_18','claimable_ETH_wei')}
 reference=enc(selected);write(LAB/'root/inputs/C859_REFERENCE.json',reference)
 return {'complete':True,'reference_sha256':sha(reference),'reference_bytes':len(reference),'RPC_calls':0}

def fresh_pair():
 first=fresh_empty_head();deadline=time.monotonic()+2
 while int(time.time())<=int(first['after_header']['timestamp'],16):
  checknode();need(time.monotonic()<deadline,'next genuine UTC second');time.sleep(.025)
 second=fresh_empty_head()
 need(second['after_header']['parentHash']==first['after_header']['hash']and first['after_header']['stateRoot']==second['after_header']['stateRoot'],'two genuine unchanged-state anchors')
 return {'complete':True,'anchors':[first['after_header'],second['after_header']],'account_transactions':0}

def prepare_context():
 admitted();root=LAB/'root';cfg=json.loads(artifact(root/'work/binding-001/CONFIGURATION_CANDIDATE.json',1048576))
 first=json.loads(read(LAB/'control/FRESH_HEAD_1.json',1048576))['after_header'];second=json.loads(read(LAB/'control/FRESH_HEAD_2.json',1048576))['after_header']
 caught=json.loads(artifact(root/'work/job-catchup-001/RESULT.json',1048576))
 need(caught['complete']is True and caught['current_head']==second,'both fresh anchors indexed')
 fixture=json.loads(read(root/'inputs/FIXTURE_MANIFEST.json',1048576));reference=json.loads(read(root/'inputs/C859_REFERENCE.json',65536))
 database=root/'work/history.sqlite';db=sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True)
 try:
  cursor=db.execute('SELECT DISTINCT b.timestamp FROM logs l JOIN blocks b ON b.chain=l.chain AND b.number=l.block_number WHERE l.chain=4663 ORDER BY b.timestamp')
  stamps=[row[0]for row in cursor];need(0<len(stamps)<=1000000,'bounded complete retained timestamps')
  need(db.execute('SELECT next_block FROM cursors WHERE chain=4663').fetchone()[0]==int(second['number'],16)+1,'actual indexed latest anchor')
 finally:db.close()
 identity=sha(json.dumps({k:v for k,v in cfg.items()if k!='rpc_urls'},sort_keys=True,separators=(',',':')).encode())
 common={'owner':'0x000000000000000000000000000000000000a0a0','nft_contract':cfg['contracts']['nft']['address'],
  'chain_id':4663,'configuration_sha256':identity,'confirmations':cfg['confirmations'],
  'token_ids':sorted(fixture['ids'],key=int),'reward_assets':cfg['assets'],'source_generation_sha256':READ_GENERATION_SHA}
 contexts=[dict(common,block_number=int(v['number'],16),block_hash=v['hash'],block_timestamp=int(v['timestamp'],16))for v in(first,second)]
 value={'schema':1,'source_generation_sha256':READ_GENERATION_SHA,'contexts':contexts,'retained_event_timestamps':stamps,'reference_anchor_timestamp':reference['anchor']['block_timestamp']}
 raw=enc(value);need(len(raw)<=1048576,'bounded actual context');write(root/'inputs/CONCURRENCY_CONTEXT.json',raw)
 return {'complete':True,'context_sha256':sha(raw),'bytes':len(raw),'timestamps':len(stamps),'anchors':[v['block_hash']for v in contexts]}

def start_catchup():
 admitted();need(props(unit_name('normal')).get('MainPID','0')=='0','no active normal job')
 value=launch(unit_name('catchup'),['/usr/bin/python3','-B','/inputs/read_job_r11_c862.py','catchup'],80,536870912)
 write(LAB/'control/JOB_catchup.json',enc(value),0o400);return {'started':True,'unit':value}

def charged_memory(value):
 need(value.get('Id')==unit_name('normal')and value.get('RootDirectory')==str(LAB/'root')and value.get('User')=='nobody','owned retained normal unit')
 path=Path('/sys/fs/cgroup/system.slice')/unit_name('normal')
 result={'available':False,'actual_MemoryMax':value.get('MemoryMax'),'MemoryPeak_property':value.get('MemoryPeak'),'cgroup_present':path.exists(),'live_PIDs':[]}
 if not path.exists():return result
 with(path/'cgroup.procs').open('rb')as handle:processes=handle.read(65537)
 need(len(processes)<=65536,'bounded actual cgroup processes')
 result['live_PIDs']=[int(v)for v in processes.split()]
 data={}
 for name in('memory.current','memory.peak','memory.max','memory.events','cgroup.procs'):
  target=path/name
  if not target.is_file():return result
  with target.open('rb')as handle:raw=handle.read(65537)
  need(len(raw)<=65536,'bounded cgroup metadata');data[name]=raw.decode().strip()
 need(data['memory.max']=='536870912','unchanged actual whole-unit512MiB')
 result.update(available=True,current_bytes=int(data['memory.current']),peak_bytes=int(data['memory.peak']),
   max_bytes=int(data['memory.max']),events={k:int(v)for k,v in(line.split()for line in data['memory.events'].splitlines())},
   live_PIDs=[int(v)for v in data['cgroup.procs'].split()])
 return result

def normal_properties():
 code,out,_=run(['/usr/bin/systemctl','show',unit_name('normal'),'--no-pager','--property=Id,LoadState,MainPID,ActiveState,SubState,InvocationID,RootDirectory,User,ExecMainCode,ExecMainStatus,MemoryMax,MemoryPeak,MemoryCurrent'])
 need(code in(0,1,4),'bounded normal unit status');return dict(v.split('=',1)for v in out.decode().splitlines()if'='in v)

def start_normal():
 admitted();root=LAB/'root';need(not(LAB/'control/JOB_normal.json').exists(),'new normal campaign only')
 for suffix in('catchup','normal'):need(props(unit_name(suffix)).get('MainPID','0')=='0','no other active work')
 cfg=artifact(root/'work/binding-001/CONFIGURATION_CANDIDATE.json',1048576);plan=read(root/'inputs/READ_PLAN.json',1048576)
 reference=read(root/'inputs/C859_REFERENCE.json',65536);context=read(root/'inputs/CONCURRENCY_CONTEXT.json',1048576)
 argv=['/usr/bin/python3','-B','/inputs/concurrency_worker_r11.py','--mode','normal',
  '--worker-sha256',TOOL_PINS['concurrency_worker_r11.py'],'--checker-sha256',TOOL_PINS['concurrency_assertions_r10.py'],
  '--plan-sha256',sha(plan),'--configuration-sha256',sha(cfg),'--reference-sha256',sha(reference),'--context-sha256',sha(context)]
 selected=policy(root,60,536870912);selected['RemainAfterExit']='yes'
 command=['/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+unit_name('normal')]
 for k,v in selected.items():command+=['--property='+k+'='+v]
 need(run(command+argv,seconds=12)[0]==0,'owned normal unit launch')
 value=normal_properties();need(value.get('MainPID','0')!='0'and value.get('ActiveState')=='active','actual started normal parent')
 write(LAB/'control/JOB_normal.json',enc(value),0o400)
 before=charged_memory(value);write(LAB/'control/NORMAL_MEMORY_BEFORE.json',enc(before),0o400)
 return {'started':True,'unit':value,'cgroup_memory':before}

def normal_status():
 lab();value=normal_properties();saved=json.loads(read(LAB/'control/JOB_normal.json',65536))
 need(value.get('InvocationID')==saved['InvocationID']and value.get('RootDirectory')==str(LAB/'root'),'same retained normal invocation')
 memory=charged_memory(value);result={'unit':value,'cgroup_memory':memory}
 path=LAB/'root/work/concurrency-normal-001/RESULT.json'
 if value.get('MainPID','0')=='0'and path.is_file():result['result']=json.loads(artifact(path,65536))
 if value.get('MainPID','0')=='0':
  need(not memory['live_PIDs'],'all descendants gone before final cgroup proof')
  if not(LAB/'control/NORMAL_MEMORY_FINAL.json').exists():write(LAB/'control/NORMAL_MEMORY_FINAL.json',enc(memory),0o400)
 return result

def stop_normal():
 value=normal_status();need(value['unit'].get('MainPID','0')=='0','normal parent must finish')
 need(run(['/usr/bin/systemctl','stop',unit_name('normal')])[0]==0,'stop owned retained normal unit')
 return {'stopped':True,'charged_memory_captured_before_teardown':value['cgroup_memory']['available']}

def stop_readlab():
 lab()
 for suffix in('catchup','normal'):need(props(unit_name(suffix)).get('MainPID','0')=='0','all campaign jobs must finish')
 current,saved=props(),json.loads(read(LAB/'control/NODE_ID.json',65536))
 need(current.get('InvocationID')==saved['InvocationID']and current.get('RootDirectory')==str(LAB/'root'),'only own node stop')
 need(run(['/usr/bin/systemctl','stop',UNIT])[0]==0 and props().get('MainPID')=='0','owned node stopped')
 return {'stopped':True,'existing_services_changed':False}
