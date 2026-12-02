"""Passed C858 measurements are historical forecast evidence, never a new run."""
import math
MICRO_LAB=Path('/opt/popl-ubuntu-backup-recovery-20261126-c814/wallet-reader-maximum-r10-20261202-c858')
MICRO_CONTROLLER='40094468e7299942894d34561832842d9cb3834ef759a115988a887b24cae5fb'
MICRO_GENERATION='b00db552d176b0e91401bafddb95e3f7f13d4f4c6c562d02cc5b6c7cd7eac540'
MICRO_ORIGINAL_DB='7de67f3fb002ddf286340f01ab2d0e1472b06a0a385b8b6aa85e3d7825397026'
MICRO_REVIEW_INVENTORY='78cbc9bd30f2aa787bf28eb303b84f0d6023baaf99c3dfeabffb3f6cee7a311b'
MICRO_SERVING_INVENTORY='2bfb4e01ea8d2ba1b4c328b13f171184283de390c29f79ceca2a7e448830bf04'
MICRO_PROBE='848bfeaeddcfe6f00822f272541f1bc586045f6b6c4b7e10c829870ac22b3a25'
MICRO_PROOF='6f42190fca38e1426554ee2ceb77ccbbc3e80e174aa89b1429cfe31f9440a628'
MICRO_CAPTURE='2039c421808e6a69e870d0cce95b4290f24d81f609b5a6e97d616cee8de39cf8'
MICRO_JOB='20ca805f079cc597155996632adc9cf95883eb78bf26d020355653d819f734e3'


def measured_conservative_forecast(actual):
    names=('protocol','complete_summary_1000','independent_complete_summary_raw_proof',
           'earnings_1000_four_currencies','one_card_detail','one_card_history',
           'independent_one_card_raw_proof','final_canonical_identity')
    need(type(actual.get('stages'))is list and len(actual['stages'])==len(names),
         'exact measured stage inventory')
    stages={row['name']:row['elapsed_ms']for row in actual['stages']}
    need(set(stages)==set(names)and all(type(stages[name])in(int,float)and
         math.isfinite(stages[name])and stages[name]>=0 for name in names),'finite complete measured stages')
    original=actual['forecast']
    need(original['API_GETs']==35 and original['ownership_pages']==1 and original['complete_summary_requests']==1 and
         original['earnings_pages']==17 and original['cards']==8 and
         original['reviewed_minimum_final_proof_reserve_ms']==1000 and original['not_a_guarantee']is True and
         type(original['estimated_journey_ms'])in(int,float)and
         math.isfinite(original['estimated_journey_ms'])and 0<original['estimated_journey_ms']<120000,
         'unchanged complete-wallet forecast and proof reserve')
    reserve=max(original['reviewed_minimum_final_proof_reserve_ms'],
                14*stages['independent_one_card_raw_proof'])+stages['independent_complete_summary_raw_proof']
    estimate=(stages['protocol']+max(1000,stages['complete_summary_1000'])+
        17*max(1000,stages['earnings_1000_four_currencies'])+8*max(1000,stages['one_card_detail'])+
        8*max(1000,stages['one_card_history'])+stages['final_canonical_identity']+reserve)
    estimate=max(estimate,original['estimated_journey_ms'])
    need(0<estimate<120000,'measured conservative full journey does not fit')
    return dict(original,recorded_probe_estimated_journey_ms=original['estimated_journey_ms'],
        recorded_probe_decision=original['decision'],estimated_journey_ms=estimate,
        forecast_includes_all_measured_prefetch_work=True,forecast_may_overcount_scheduler_wait=True,
        decision='NEW_FRESH_ANCHOR_REQUIRED')


def reuse_micro_inventory():
    need(os.geteuid()==0,'owned stopped micro inventory')
    def stopped():
        for suffix in ('node','catchup','catchup-full','micro','full','heads',
                       'api-micro','proxy-micro','api-full','proxy-full'):
            need(props('popl-wallet-reader-maximum-r10-20261202-c858-'+suffix+'.service').get('MainPID','0')=='0',
                 'all measured source units must be stopped')
    stopped();root=MICRO_LAB/'root';files={}
    def item(relative,maximum=1048576):
        raw=artifact(MICRO_LAB/relative,maximum)
        files[relative]={'bytes':len(raw),'sha256':sha(raw)}
        return raw
    def obj(relative,maximum=1048576):
        value=json.loads(item(relative,maximum));need(type(value)is dict,'object micro inventory');return value
    identity=obj('control/LAB_ID.json');gate=obj('control/READ_GATE_001.json')
    plan=obj('root/inputs/READ_PLAN.json');generation=obj('root/inputs/SOURCE_GENERATION_R10.json')
    review_reuse=obj('control/REUSE_RESULT.json');serving_reuse=obj('control/REUSE_SERVING_RESULT.json')
    reviews=obj('control/REUSE_INVENTORY.json');servings=obj('control/REUSE_SERVING_INVENTORY.json')
    need(identity['controller_sha256']==gate['controller_sha256']==MICRO_CONTROLLER and
         identity['new_source_generation_sha256']==plan['generation_sha256']==MICRO_GENERATION and
         files['root/inputs/SOURCE_GENERATION_R10.json']['sha256']==MICRO_GENERATION and
         gate['complete']is True and gate['all1000_rights_verified']is True and
         review_reuse['complete']is True and review_reuse['inventory_sha256']==MICRO_REVIEW_INVENTORY and
         serving_reuse['complete']is True and serving_reuse['inventory_sha256']==MICRO_SERVING_INVENTORY and
         files['control/REUSE_INVENTORY.json']['sha256']==MICRO_REVIEW_INVENTORY and
         files['control/REUSE_SERVING_INVENTORY.json']['sha256']==MICRO_SERVING_INVENTORY and
         plan['history_database_sha256']==MICRO_ORIGINAL_DB,'actual measured source and exact prior positive evidence')
    for folder,pins in (('source-next',{**generation['source_files'],**generation['runtime_additional_files']}),
                        ('source-website',generation['website_files'])):
        need(len(pins)==(129 if folder=='source-next'else 26),'closed measured source scope')
        for name,digest in pins.items():
            need(not Path(name).is_absolute()and '..'not in Path(name).parts and
                 sha(read(root/folder/name,1048576))==digest,'unchanged measured source bytes')
    bound_raw=item('root/work/binding-001/CONFIGURATION_CANDIDATE.json')
    manifest_raw=item('root/work/manifest-001/MANIFEST.json',2*1048576)
    literal_raw=item('root/work/checkpoint-review-001/LITERAL_EXPECTATIONS.json')
    need(sha(bound_raw)==reviews['files']['root/work/binding-001/CONFIGURATION_CANDIDATE.json']['sha256'] and
         sha(manifest_raw)==servings['files']['root/work/manifest-001/MANIFEST.json']['sha256'] and
         sha(literal_raw)==reviews['files']['root/work/checkpoint-review-001/LITERAL_EXPECTATIONS.json']['sha256'],
         'same reviewed configuration manifest and literal reference')
    for relative,digest in (('root/inputs/micro_source10_r10_v2.mjs',MICRO_PROBE),
            ('root/tools/maximum_raw_proofs_r10.mjs',MICRO_PROOF),
            ('root/tools/maximum_capture.mjs',MICRO_CAPTURE),('root/inputs/read_job_r10_c858.py',MICRO_JOB)):
        need(sha(item(relative,65536))==digest,'actual measured private source and checker')
    pins=obj('root/work/micro-pins-001.json')
    need(pins==dict(proof_module_sha256=MICRO_PROOF,capture_module_sha256=MICRO_CAPTURE,
         website_source_sha256=generation['website_files'],manifest_sha256=sha(manifest_raw),
         literal_reference_sha256=sha(literal_raw),source_generation_sha256=MICRO_GENERATION,
         origin='http://127.0.0.1:19729',probe_sha256=MICRO_PROBE,final_proof_reserve_ms=1000),
         'exact actual measured probe inputs')
    actual=obj('root/work/micro-001/RESULT.json')
    need(actual['complete']is True and actual['GETs']==5 and type(actual['RPCs'])is int and 0<=actual['RPCs']<=2048 and
         actual['nfts_in_aggregate']==1000 and actual['descriptors']==66 and actual['card_count']==1 and
         actual['accounting_version']==7 and actual['complete_wallet_summary_profile']==1 and
         actual['full_86400_verified']is True and actual['independent_complete_summary_raw_proof']['complete']is True and
         actual['independent_complete_summary_raw_proof']['verified_NFTs']==1000 and
         type(actual['elapsed_ms'])in(int,float)and math.isfinite(actual['elapsed_ms'])and 0<=actual['elapsed_ms']<120000 and
         type(actual['final_snapshot_age_ms'])in(int,float)and math.isfinite(actual['final_snapshot_age_ms'])and
         0<=actual['final_snapshot_age_ms']<120000 and actual['manifest_sha256']==sha(manifest_raw) and
         actual['literal_reference_sha256']==sha(literal_raw) and
         actual['source_pins_sha256']==files['root/work/micro-pins-001.json']['sha256'] and
         actual['signing_or_adoption']is False and actual['production_approved']is False,
         'actual successful five GET maximum summary and independent financial proof')
    observations=json.loads(item('root/work/micro-001/REQUESTS.json'))
    need(type(observations)is list,'actual measured request observations')
    apis=[row for row in observations if row.get('kind')=='API']
    rpcs=[row for row in observations if row.get('kind')=='RPC']
    need(len(apis)==5 and all(row.get('status')==200 for row in apis)and len(rpcs)==actual['RPCs'] and
         len(apis)+len(rpcs)==len(observations),'all five actual replies passed with exact RPC count')
    job=obj('root/work/job-micro-001/RESULT.json')
    capture=obj('root/work/job-micro-001/CAPTURE.json')
    stdout=item('root/work/job-micro-001/stdout.raw');stderr=item('root/work/job-micro-001/stderr.raw')
    forecast=measured_conservative_forecast(actual)
    need(job['complete']is True and job['phase']=='micro'and job['exit_code']==0 and
         job['consumer_result_sha256']==files['root/work/micro-001/RESULT.json']['sha256'] and
         job['elapsed_ms']==actual['elapsed_ms']and job['final_snapshot_age_ms']==actual['final_snapshot_age_ms']and
         job['RPCs']==actual['RPCs']and job['forecast']==forecast and capture['complete']is True and
         capture['truncated']is False and capture['stdout_bytes']==len(stdout)and capture['stdout_sha256']==sha(stdout)and
         capture['stderr_bytes']==len(stderr)and capture['stderr_sha256']==sha(stderr)and
         not(root/'work/full-001/RESULT.json').exists(),'actual completed micro source-bound measurement, not full acceptance')
    stopped()
    return {'schema':1,'complete':True,'source_controller_sha256':MICRO_CONTROLLER,
      'source_generation_sha256':MICRO_GENERATION,'prior_review_inventory_sha256':MICRO_REVIEW_INVENTORY,
      'prior_serving_inventory_sha256':MICRO_SERVING_INVENTORY,'original_history_database_sha256':MICRO_ORIGINAL_DB,
      'files':files,'actual_GETs':5,'actual_HTTP200s':5,'actual_RPCs':actual['RPCs'],
      'actual_probe_elapsed_ms':actual['elapsed_ms'],'actual_probe_final_snapshot_age_ms':actual['final_snapshot_age_ms'],
      'measured_conservative_forecast':forecast,'historical_probe_not_new_execution':True,
      'full35_acceptance':False,'old_heads_or_caughtup_database_read_or_copied':False,
      'RPC_calls':0,'remote_files_written':0,'adoption':False,'production_approved':False}


def reuse_micro_completed(expected_sha):
    lab();need(re.fullmatch('[0-9a-f]{64}',expected_sha or ''),'external passed micro inventory digest required')
    need(not(LAB/'control/NODE_ID.json').exists(),'all forecast evidence reuse before node start')
    prior=json.loads(read(LAB/'control/REUSE_RESULT.json',1048576))
    serving=json.loads(read(LAB/'control/REUSE_SERVING_RESULT.json',1048576))
    need(prior['complete']is True and prior['inventory_sha256']==MICRO_REVIEW_INVENTORY and
         serving['complete']is True and serving['inventory_sha256']==MICRO_SERVING_INVENTORY,
         'exact prior positive build review configuration and manifest reused first')
    inventory=reuse_micro_inventory();inventory_raw=enc(inventory)
    need(sha(inventory_raw)==expected_sha,'external immutable measured forecast inventory differs')
    root=LAB/'root';old=MICRO_LAB/'root'
    need(sha(artifact(root/'work/history.sqlite',134217728))==MICRO_ORIGINAL_DB and
         artifact(root/'inputs/state.json',134217728)==artifact(old/'inputs/state.json',134217728)and
         artifact(root/'work/manifest-001/MANIFEST.json',2*1048576)==artifact(old/'work/manifest-001/MANIFEST.json',2*1048576)and
         artifact(root/'work/binding-001/CONFIGURATION_CANDIDATE.json',1048576)==
         artifact(old/'work/binding-001/CONFIGURATION_CANDIDATE.json',1048576),
         'same original economic state and source configuration before historical forecast reuse')
    copied={}
    for relative,row in inventory['files'].items():
        direct=relative=='root/work/micro-001/RESULT.json'
        target=LAB/relative if direct else root/'reuse-evidence-r10-c858-micro'/relative
        need(target.is_relative_to(root)and not target.exists(),'exclusive historical forecast evidence copy')
        target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        if direct:os.chown(target.parent,65534,65534);os.chmod(target.parent,0o700)
        raw=artifact(MICRO_LAB/relative,2*1048576)
        need(len(raw)==row['bytes']and sha(raw)==row['sha256'],'unchanged externally reviewed historical micro evidence')
        write(target,raw,0o400,65534 if direct else 0);copied[str(target.relative_to(root))]=row
    proof={'schema':1,'complete':True,'inventory_sha256':expected_sha,'source_lab':'R10_c858',
      'source_generation_sha256':MICRO_GENERATION,'files':copied,'historical_forecast_evidence_only':True,
      'probe_rerun':False,'full35_acceptance':False,'new_full_anchor_and_all_final_proofs_required':True,
      'old_heads_or_caughtup_database_reused':False,'failed_readiness_activated_in_new_work':False,
      'old_failed_outputs_changed':False,'source_or_configuration_adopted':False,'production_approved':False}
    write(LAB/'control/REUSE_MICRO_INVENTORY.json',inventory_raw,0o400)
    write(LAB/'control/REUSE_MICRO_RESULT.json',enc(proof),0o400)
    return {key:value for key,value in proof.items()if key!='files'}
