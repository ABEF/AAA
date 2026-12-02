"""Finite real HTTP admission/disconnect plus stock30s child cleanup; isolated only."""
import argparse,ast,hashlib,http.client,importlib.util,json,os,signal,socket,sys,threading,time,traceback
from concurrent.futures import ThreadPoolExecutor
from multiprocessing.context import SpawnContext,SpawnProcess
from pathlib import Path
from unittest.mock import patch
I,W,S=Path('/inputs'),Path('/work'),Path('/source-next')
GEN='e6b16f592bbd3a22d16e1a19217f559b36ee0278c10eb1a8e3b4a988fcd5922b'
CHECKER='a06cfb5ae515cfb2c85d59024afced58d352e33e6261033210f2ebafe5e65717'
NORMAL_SHA='d7eb0ddcb305f1c0a88dc8f8b98fd1ba04fbd5bcdfa5fbd0fd67755d8cf86eaf'
sha=lambda value:hashlib.sha256(value).hexdigest()
STOPPED=[]

def need(value,reason):
 if not value:raise ValueError(reason)

def raw(path,maximum=1048576):
 with Path(path).open('rb')as handle:value=handle.read(maximum+1)
 need(len(value)<=maximum,'bounded private secondary input');return value

def file_sha(path):
 digest=hashlib.sha256()
 with Path(path).open('rb')as handle:
  for chunk in iter(lambda:handle.read(1048576),b''):digest.update(chunk)
 return digest.hexdigest()

def import_module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def save(path,value):
 data=(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
 need(len(data)<=65536,'bounded secondary metadata')
 with path.open('xb')as handle:handle.write(data);handle.flush();os.fsync(handle.fileno())

class StoppedOwnSpawn(SpawnProcess):
 def start(self):
  super().start()
  process=Path('/proc')/str(self.pid)
  state=raw(process/'stat',4096).rsplit(b')',1)[1].split()
  need(int(state[1])==os.getpid()and os.path.samefile(process/'root','/'),'exact newly spawned timeout child')
  need([line.split()[1:]for line in raw(process/'status',65536).splitlines()if line.startswith(b'Uid:')]==[[b'65534']*4],
       'owned stopped child uid')
  cgroup=raw(process/'cgroup',16384)
  need(cgroup==raw('/proc/self/cgroup',16384),'stopped child belongs to exact parent cgroup')
  os.kill(self.pid,signal.SIGSTOP)
  until=time.monotonic()+1
  while True:
   after=raw(process/'stat',4096).rsplit(b')',1)[1].split()
   need(after[19]==state[19]and after[1]==state[1],'stopped child identity remained stable')
   if after[0]in(b'T',b't'):break
   need(time.monotonic()<until,'tracked child stop must be observed');time.sleep(.005)
  need(raw(process/'cgroup',16384)==cgroup and os.path.samefile(process/'root','/'),'stopped child cgroup and root stayed stable')
  STOPPED.append({'pid':self.pid,'start_ticks':after[19].decode(),'actual_state':after[0].decode(),'cgroup_sha256':sha(cgroup),
                  'parent_pid':os.getpid(),'stock_Process_start_used':True,'signal':'SIGSTOP'})

class StoppedOwnContext(SpawnContext):
 Process=StoppedOwnSpawn

def prepare_inputs(a):
    need(os.geteuid() == 65534 and file_sha(__file__) == a.worker_sha256 and (a.mode == 'normal'), 'reviewed unprivileged normal rehearsal only')
    plan_raw = raw(I / 'READ_PLAN.json')
    config_raw = raw(W / 'binding-001/CONFIGURATION_CANDIDATE.json')
    reference_raw = raw(I / 'C859_REFERENCE.json')
    context_raw = raw(I / 'SECONDARY_CONTEXT.json')
    need(sha(plan_raw) == a.plan_sha256 and sha(config_raw) == a.configuration_sha256 and (sha(reference_raw) == a.reference_sha256) and (sha(context_raw) == a.context_sha256), 'externally pinned actual rehearsal inputs')
    plan, config = (json.loads(plan_raw), json.loads(config_raw))
    reference, context = (json.loads(reference_raw), json.loads(context_raw))
    del reference_raw, context_raw
    generation_raw = raw(I / 'SOURCE_GENERATION_R11.json')
    need(sha(generation_raw) == plan['generation_sha256'] == GEN, 'actual R11 source generation')
    generation = json.loads(generation_raw)
    sources = {**generation['source_files'], **generation['runtime_additional_files']}
    need(len(sources) == 129 and generation['reader_generation'] == 'R11' and (generation['production_adoption'] is False), 'complete unadopted129-file source required')
    for name, digest in sources.items():
        need(sha(raw(S / name)) == digest, 'actual R11 source changed')
    checker_path = I / 'concurrency_assertions_r10.py'
    need(file_sha(checker_path) == a.checker_sha256 == CHECKER, 'exact reviewed pure output checker')
    checker = import_module('isolated_concurrency_output_checker', checker_path)
    guard_path = Path('/reader-tools/read_inputs_r11.py')
    need(file_sha(guard_path) == plan['read_inputs_tool_sha256'], 'exact owned-node guard')
    guard = import_module('isolated_concurrency_node_guard', guard_path)
    identity_raw = raw(I / 'NODE_READER_ID.json')
    identity = json.loads(identity_raw)
    need(sha(identity_raw) == plan['node_reader_identity_sha256'], 'actual own node identity')
    guard.guard(identity)
    need(config['chain_id'] == 4663 and config['accounting_version'] == 7 and (type(config['wallet_summary_batch']) is int) and (config['wallet_summary_batch'] == 1) and (config['wallet_read_batch'] == 1) and (config['max_block_age_seconds'] == 120) and (config['rpc_urls'] == ['http://127.0.0.1:19727']) and ('predecessors' not in config), 'unchanged exact original read-only configuration')
    binding = json.loads(raw(W / 'binding-001/RESULT.json'))
    need(binding['complete'] is True and binding['configuration_sha256'] == sha(config_raw), 'actual reviewed R11 checkpoint binding')
    checkpoint = config['earnings_history']['checkpoint']
    checkpoint_path = Path(checkpoint['path'])
    database = Path(config['history']['database'])
    need(checkpoint_path.is_relative_to(W) and checkpoint_path.stat().st_size <= 32 * 1048576 and (file_sha(checkpoint_path) == checkpoint['sha256']) and (database == W / 'history.sqlite'), 'actual bounded source-matching checkpoint and database')
    database_sha = file_sha(database)
    wal = Path(str(database) + '-wal')
    need(not wal.exists() or wal.stat().st_size == 0, 'committed actual complete history')
    need(type(context) is dict and context['schema'] == 1 and (context['source_generation_sha256'] == GEN) and (type(context['contexts']) is list) and (len(context['contexts']) == 2), 'exact two-anchor rehearsal context required')
    contexts = context['contexts']
    projection_identity = sha(json.dumps({key: value for key, value in config.items() if key != 'rpc_urls'}, sort_keys=True, separators=(',', ':'), allow_nan=False).encode())
    need(contexts[1]['block_number'] == contexts[0]['block_number'] + 1 and contexts[1]['block_hash'] != contexts[0]['block_hash'] and (contexts[1]['block_timestamp'] > contexts[0]['block_timestamp']) and all((c['source_generation_sha256'] == GEN and c['owner'] == contexts[0]['owner'] and (c['configuration_sha256'] == projection_identity) for c in contexts)), 'two genuine current anchors and one actual reviewed configuration')
    window_proofs = [checker.check_window_membership(context['reference_anchor_timestamp'], c['block_timestamp'], context['retained_event_timestamps']) for c in contexts]
    need(context['reference_anchor_timestamp'] == reference['anchor']['block_timestamp'], 'original C859 reference timestamp differs')
    del context['retained_event_timestamps']
    return locals()

def run(a):
 normal_path=I/'concurrency_worker_r11.py'
 need(file_sha(normal_path)==a.normal_sha256==NORMAL_SHA,'exact retained normal helper')
 normal=import_module('secondary_normal_helpers',normal_path)
 setup=argparse.Namespace(**vars(a));setup.mode='normal'
 inputs=prepare_inputs(setup)
 config,contexts,reference,checker=(inputs[k]for k in('config','contexts','reference','checker'))
 guard,identity=inputs['guard'],inputs['identity']
 output=W/'concurrency-secondary-001';output.mkdir(mode=0o700)
 started=time.monotonic();result={'schema':1,'complete':False,'mode':'secondary','source_generation_sha256':GEN,
  'worker_sha256':a.worker_sha256,'normal_sha256':a.normal_sha256,'checker_sha256':a.checker_sha256,
  'context_sha256':a.context_sha256,'reference_sha256':a.reference_sha256,'plan_sha256':a.plan_sha256,
  'configuration_file_sha256':a.configuration_sha256,'HTTP_port':19730,'limits_overridden':False,
  'public_transactions':0,'production_approved':False,'distinct_owner_qualification':False,
  'scope':'Real default same-client2 admission/429/disconnect bounded finish, then stock30s stopped-own-child cleanup and healthy reuse. Not proxy/Origin/provider or user-capacity qualification.'}
 sys.path.insert(0,str(S))
 from frontend_api import worker
 from frontend_api.admission import ClientAdmission
 from frontend_api.server import ReadServer,handler
 from zzz_ops.errors import WorkLimit
 from zzz_ops.work_budget import Budget
 budget=Budget();need(worker.HARD_SECONDS==30 and worker.MAX_RESULT==1048576 and budget.calls==1024 and budget.posts==2048 and
    24.9<budget.deadline-budget.clock()<=25,'unchanged secondary production envelopes')
 sampler=normal.Processes();sampler.thread.start();pool=server=server_thread=executor=disconnected=None
 stage='eager_parent_pool'
 def active(admission):
  with admission._lock:
   row=admission._clients.get('127.0.0.1');return 0 if row is None else row.active
 def healthy():
  return(pool._available.qsize()==4 and all(c._unreaped is None and not c._lock.locked()for c in pool._clients)and
     not any(t.name=='popl-checkpoint-admission-send'for t in threading.enumerate())and
     not sampler.snapshot()[1]and normal.request_directories()==temporary_before)
 def wait_healthy(admission=None,seconds=35):
  until=time.monotonic()+seconds
  while not(healthy()and(admission is None or active(admission)==0)):
   need(sampler.error is None and time.monotonic()<until,'bounded child sender tempdir lease and admission cleanup')
   time.sleep(.01)
 def get(path):
  connection=http.client.HTTPConnection('127.0.0.1',19730,timeout=35)
  try:
   connection.request('GET',path,headers={'Host':'127.0.0.1:19730'})
   response=connection.getresponse();body=response.read(1048577)
   need(len(body)<=1048576,'bounded actual HTTP reply');return response.status,json.loads(body)
  finally:connection.close()
 try:
  save(output/'STAGE_http.json',{'stage':stage,'actual_UTC':time.time()})
  pool=worker.WorkerPool(config,workers=4,reuse_checkpoint_admission=True)
  need(type(pool._clients)is tuple and len(pool._clients)==4,'four bounded retained supervisors')
  temporary_before=normal.request_directories()
  admission=ClientAdmission()
  need(admission.max_active==2 and admission.capacity==4096,'default client admission preserved')
  server=ReadServer(('127.0.0.1',19730),handler(pool),max_connections=8,admission=admission)
  server_thread=threading.Thread(target=server.serve_forever,name='popl-secondary-http',daemon=False);server_thread.start()
  c=contexts[0];owner,block=c['owner'],c['block_number']
  disconnected=socket.create_connection(('127.0.0.1',19730),timeout=2)
  disconnected.sendall(('GET /v1/wallets/'+owner+'/aggregate/'+str(block)+'/0 HTTP/1.0\r\nHost: 127.0.0.1:19730\r\n\r\n').encode())
  executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='popl-secondary-client')
  survivor=executor.submit(get,'/v1/wallets/'+owner+'/aggregate/'+str(block)+'/4')
  stage='actual_HTTP_two_active'
  until=time.monotonic()+10
  while True:
   live,seen=sampler.state()
   if active(admission)==2 and len(live)==2 and pool._available.qsize()==2 and not survivor.done():break
   need(sampler.error is None and time.monotonic()<until and not survivor.done(),'two actual admitted HTTP children not observed')
   time.sleep(.005)
  before_overload=set(seen)
  status,body=get('/v1/protocol')
  need(status==429 and body=={'error':'client_busy'},'third same-client request must refuse429')
  result['same_client_overload']={'actual_status':status,'error':'client_busy','active_before':2,'new_work_not_admitted':True}
  disconnected.shutdown(socket.SHUT_RDWR);disconnected.close();disconnected=None
  result['disconnect']={'actual_socket_closed':True,'cancellation_or_resend_requested':False,
                        'policy':'Already admitted work may finish within its stock worker envelope'}
  status,body=survivor.result(timeout=35)
  need(status==200,'other actual HTTP request must remain healthy')
  result['surviving_HTTP_reply']=checker.check_reply(body,kind='aggregate',asset_offset=4,context=c,reference=reference)
  del body
  executor.shutdown(wait=True);executor=None
  wait_healthy(admission)
  need(sampler.state()[1]==before_overload and len(before_overload)==2,'third rejection and disconnect must not add a child')
  status,body=get('/v1/protocol')
  need(status==200 and body.get('schema')==2 and body.get('chain_id')==4663,'healthy HTTP after disconnect cleanup')
  del body
  wait_healthy(admission,seconds=3)
  server.shutdown();server.server_close();server_thread.join(2)
  need(not server_thread.is_alive(),'actual HTTP handler threads settled');server=server_thread=None
  stage='stock30s_timeout_and_cleanup'
  save(output/'STAGE_timeout.json',{'stage':stage,'actual_UTC':time.time(),'HARD_SECONDS':worker.HARD_SECONDS})
  original=worker.multiprocessing.get_context
  own=StoppedOwnContext()
  def context_factory(method=None):
   need(method=='spawn','only normal explicit spawn selected');return own
  need(healthy(),'pool must be idle before observing exact timeout supervisor')
  timed_out_client=pool._available.queue[0]
  timeout_started=time.monotonic()
  with patch.object(worker.multiprocessing,'get_context',side_effect=context_factory):
   try:pool.protocol()
   except WorkLimit as error:
    need(error.reason=='deadline','only actual stock hard deadline qualifies')
   else:raise ValueError('Stopped actual child did not reach the stock hard deadline')
  timeout_elapsed=time.monotonic()-timeout_started
  need(len(STOPPED)==1 and 30<=timeout_elapsed<36,'actual unchanged30s timeout and bounded stock cleanup')
  wait_healthy(seconds=2)
  need(pool._available.queue[-1]is timed_out_client,'exact timed-out supervisor returned to FIFO tail')
  try:
   old_state=raw(Path('/proc',str(STOPPED[0]['pid']),'stat'),4096).rsplit(b')',1)[1].split()
   need(old_state[19].decode()!=STOPPED[0]['start_ticks'],'stock timeout child is reaped')
  except FileNotFoundError:pass
  result['timeout']={'actual_elapsed_seconds':timeout_elapsed,'tracked_stopped_child':STOPPED[0],
   'HARD_SECONDS':worker.HARD_SECONDS,'actual_error':'deadline','stock_reaping_and_sender_cleanup_verified':True,
   'harness_kill_or_resume_after_stop':False}
  # No HTTP server or concurrent pool dispatch remains. Exercise this exact
  # stock supervisor directly rather than rotating three unrelated FIFO slots.
  recovered=timed_out_client.protocol()
  need(recovered.get('schema')==2 and recovered.get('chain_id')==4663,'actual healthy request after timeout')
  del recovered;wait_healthy(seconds=2)
  result.update(complete=True,HTTP_requests=4,HTTP_expected_200=2,HTTP_expected_429=1,
                disconnected_HTTP_requests=1,all_four_supervisors_available=True,
                tempdirs_and_senders_settled=True,healthy_after_real_timeout=True,
                same_timed_out_supervisor_stock_recovery=True,
                recovery_scope='Direct stock WorkerClient on the exact timed-out supervisor; no concurrent pool dispatch; four pool slots independently recovered')
 except Exception as error:
  result.update(complete=False,stage=stage,error_kind=type(error).__name__,reason_sha256=sha(str(error).encode()),
   safe_trace=[{'source':Path(f.filename).name,'function':f.name,'line':f.lineno}for f in traceback.extract_tb(error.__traceback__)[-10:]])
 finally:
  if disconnected is not None:disconnected.close()
  if executor is not None:executor.shutdown(wait=True,cancel_futures=True)
  if server is not None:server.shutdown();server.server_close()
  if server_thread is not None:server_thread.join(2)
  try:result['process_observation']=sampler.finish()
  except Exception as error:result.update(complete=False,stage='owned_process_observation',error_kind=type(error).__name__)
 guard.guard(identity)
 need(raw(I/'READ_PLAN.json')==inputs['plan_raw']and raw(W/'binding-001/CONFIGURATION_CANDIDATE.json')==inputs['config_raw']and
      file_sha(inputs['database'])==inputs['database_sha']and
      (not inputs['wal'].exists()or inputs['wal'].stat().st_size==0)and
      file_sha(inputs['checkpoint_path'])==inputs['checkpoint']['sha256'],'secondary source history and checkpoint unchanged')
 for name,digest in inputs['sources'].items():need(sha(raw(S/name))==digest,'actual source unchanged after secondary')
 result['total_elapsed_ms']=1000*(time.monotonic()-started)
 result['final_oldest_snapshot_age_ms']=1000*(time.time()-contexts[0]['block_timestamp'])
 if result['complete']:need(result['total_elapsed_ms']<60000 and 0<=result['final_oldest_snapshot_age_ms']<120000,'bounded secondary runtime and actual snapshot age')
 save(output/'RESULT.json',result);print(json.dumps(result,sort_keys=True));return 0 if result['complete']else 1

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mode',required=True,choices=('secondary',))
 for name in('worker-sha256','normal-sha256','checker-sha256','plan-sha256','configuration-sha256','reference-sha256','context-sha256'):p.add_argument('--'+name,required=True)
 raise SystemExit(run(p.parse_args()))
