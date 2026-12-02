// NEW R10 complete-summary cost probe; never complete-wallet acceptance.
import {readFile,open,mkdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';

const args={};
for(const item of process.argv.slice(2)){
  const at=item.indexOf('=');if(at<3||!item.startsWith('--'))throw Error('Use --name=value');
  const name=item.slice(2,at);if(name in args)throw Error('Duplicate argument');args[name]=item.slice(at+1);
}
const names=['website','manifest','pins','pins-sha256','owner','output','proof','module'];
if(Object.keys(args).length!==names.length||names.some(name=>!args[name]))throw Error('Exact reviewed arguments required');
const sha=value=>createHash('sha256').update(value).digest('hex');
const readBounded=async(path,max)=>{const handle=await open(path,'r');try{const bytes=Buffer.alloc(max+1);let size=0;while(size<bytes.length){const got=await handle.read(bytes,size,bytes.length-size,null);if(!got.bytesRead)break;size+=got.bytesRead;}if(size>max)throw Error('Input exceeds reviewed bound');return bytes.subarray(0,size);}finally{await handle.close();}};
const website=resolve(args.website),output=resolve(args.output);
if(website!=='/source-website'||![args.manifest,args.pins,output].every(p=>resolve(p).startsWith('/work/'))||!/^0x[0-9a-f]{40}$/.test(args.owner))throw Error('Owned isolated source/work paths required');
const pinRaw=await readBounded(args.pins,1048576);
if(!/^[0-9a-f]{64}$/.test(args['pins-sha256'])||sha(pinRaw)!==args['pins-sha256'])throw Error('Reviewed probe pins differ');
const pins=JSON.parse(pinRaw);
if(Object.keys(pins.website_source_sha256).length!==26)throw Error('Complete reviewed website source map required');
if(sha(await readFile(new URL(import.meta.url)))!==pins.probe_sha256||resolve(args.module)!=='/tools/maximum_raw_proofs_r10.mjs'||sha(await readBounded(args.module,65536))!==pins.proof_module_sha256)throw Error('Probe/proof source differs');
for(const [name,digest]of Object.entries(pins.website_source_sha256)){
  if(name.startsWith('/')||name.includes('..')||sha(await readFile(join(website,name)))!==digest)throw Error('Reviewed consumer source differs');
}
const manifestRaw=await readBounded(args.manifest,2*1048576);
if(sha(manifestRaw)!==pins.manifest_sha256)throw Error('Reviewed manifest differs');
const proofRaw=await readBounded(args.proof,1048576);if(!resolve(args.proof).startsWith('/work/')||sha(proofRaw)!==pins.literal_reference_sha256)throw Error('Independent proof differs');
const proof=JSON.parse(proofRaw);const manifest=JSON.parse(manifestRaw),origin=new URL(pins.origin),rpcURL=new URL(manifest.rpc_url);
if(origin.href!=='http://127.0.0.1:19729/'||rpcURL.href!=='http://127.0.0.1:19727/'||manifest.environment!=='rehearsal'||manifest.schema!==5||manifest.source_profile!==10||manifest.chain_id!==4663||manifest.max_age_seconds!==120||manifest.wallet_summary_profile!==1||proof.owner!==args.owner||proof.source_generation_sha256!==pins.source_generation_sha256)throw Error('Reviewed isolated Source10/120s profile required');
if(!Number.isInteger(pins.final_proof_reserve_ms)||pins.final_proof_reserve_ms<0||pins.final_proof_reserve_ms>30000)throw Error('Explicit reviewed final-proof allowance required');
await mkdir(output,{recursive:false});
const save=async(name,value)=>{const raw=JSON.stringify(value,null,2)+'\n';if(Buffer.byteLength(raw)>1048576)throw Error('Probe output exceeds one MiB');await writeFile(join(output,name),raw,{flag:'wx'});};
const {DeploymentAPI}=await import(pathToFileURL(join(website,'deployment-api.js')).href);
const {Source10Profile}=await import(pathToFileURL(join(website,'deployment-source10.js')).href);
const {independentReader,verifyCompleteSummary}=await import(pathToFileURL(args.module).href);
const started=performance.now(),controller=new AbortController(),timer=setTimeout(()=>controller.abort(),120000),observations=[],stages=[];
const realFetch=globalThis.fetch.bind(globalThis);let gets=0,rpcs=0,anchor=null,failure=null;
// Only failed replies: bounded sanitized metadata, never raw bodies/configuration.
const failureMetadata=async(response,row)=>{
  const reader=response.body?.getReader();if(!reader)return;
  const pieces=[];let size=0;
  try{while(true){const next=await reader.read();if(next.done)break;size+=next.value.byteLength;if(size>65536){row.error_body_exceeded_bound=true;await reader.cancel();return;}pieces.push(Buffer.from(next.value));}}
  finally{reader.releaseLock();}
  const body=Buffer.concat(pieces);row.error_body_bytes=body.length;row.error_body_sha256=sha(body);
  try{const parsed=JSON.parse(body),allowed=['confirmed_projection_unavailable','service_busy','unknown_endpoint','invalid_host','request_body_not_allowed','invalid_wallet_address','invalid_cursor','invalid_snapshot','nft_not_minted'];if(allowed.includes(parsed?.error))row.public_error_code=parsed.error;}
  catch{row.public_error_code='unrecognized_or_nonjson';}
};
const fetcher=async(url,options={})=>{
  if(controller.signal.aborted||performance.now()-started>=120000)throw Error('Probe deadline exceeded');
  const endpoint=new URL(url),begin=performance.now(),rpc=endpoint.href===rpcURL.href;
  if(rpc){
    if(options.method!=='POST'||++rpcs>2048)throw Error('Read RPC budget exceeded');
    const body=JSON.parse(options.body);
    if(Object.keys(body).sort().join()!=='id,jsonrpc,method,params'||!['eth_chainId','eth_blockNumber','eth_getBlockByNumber','eth_getCode','eth_call','eth_getBalance'].includes(body.method))throw Error('Unexpected RPC');
    observations.push({kind:'RPC',method:body.method,started_ms:begin-started});
  }else{
    if(endpoint.origin!==origin.origin||options.method!=='GET'||!endpoint.pathname.startsWith(manifest.api_prefix+'/v1/')||++gets>5)throw Error('Unexpected probe API request');
    observations.push({kind:'API',path:endpoint.pathname,started_ms:begin-started});
  }
  const row=observations.at(-1),signal=options.signal?AbortSignal.any([options.signal,controller.signal]):controller.signal;
  const result=await realFetch(url,{...options,signal});
  row.status=result.status;row.headers_elapsed_ms=performance.now()-begin;
  if(result.status!==200){await failureMetadata(result,row);throw Error('Actual probe response unavailable');}
  return result;
};
const raw=value=>{if(typeof value!=='string'||! /^(0|[1-9][0-9]*)$/.test(value))throw Error('Exact decimal amount required');return BigInt(value);};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const stage=async(name,work)=>{const began=performance.now(),beforeGets=gets,beforeRPC=rpcs,beforeObservations=observations.length;const result=await work(),elapsed=performance.now()-began,firstAPI=observations.slice(beforeObservations).find(row=>row.kind==='API'),wait=firstAPI?Math.max(0,firstAPI.started_ms-(began-started)):0;stages.push({name,elapsed_ms:elapsed,pre_fetch_elapsed_ms:wait,active_after_fetch_ms:elapsed-wait,GETs:gets-beforeGets,RPCs:rpcs-beforeRPC,response_json_bytes:Buffer.byteLength(JSON.stringify(result))});return result;};
try{
  const api=new DeploymentAPI(manifest,{origin:origin.origin,fetcher});
  if(!(api.native instanceof Source10Profile)||api.identity!==DeploymentAPI.prototype.identity||api.provenance!==DeploymentAPI.prototype.provenance)throw Error('Normal source/authentication required');
  const protocol=await stage('protocol',()=>api.protocol(controller.signal));anchor=protocol.provenance;
  if(protocol.wallet_view_profile!==2||protocol.complete_wallet_summary_profile!==1||protocol.fixed_block_nft_view_profile!==1)throw Error('Exact configured wallet/card capabilities required');
  const fixed={blockHash:anchor.block_hash,requireCanonical:true};
  const assets=[...manifest.reward_assets].sort((a,b)=>a.address.localeCompare(b.address));
  if(assets.length!==66)throw Error('Complete66-descriptor fixture required');
  const own=await stage('complete_summary_1000',async()=>{
    const p=await api.walletCompleteSummary(args.owner,anchor.block_number,controller.signal),provenance=p.provenance,history=p.history;
    if(p.schema!==1||p.kind!=='fixed_block_complete_wallet_summary'||p.available!==true||p.chain_id!==manifest.chain_id||p.count!==1000||p.verified_count!==1000||p.complete!==true||!Array.isArray(p.token_ids)||p.token_ids.length!==1000||p.wallet!==args.owner||p.nft_contract!==manifest.contracts.nft.address)throw Error('Actual complete summary inventory unavailable');
    if(['offset','next_offset','chunk_size','asset_offset','asset_count','asset_chunk_size','asset_ids','selected_asset_ids','asset_inventory_sha256','next_asset_offset','earnings','earnings_error'].some(key=>key in p))throw Error('Complete summary contains an old partial-page wire');
    if(!provenance||provenance.block_hash!==anchor.block_hash||provenance.block_number!==anchor.block_number||provenance.block_timestamp!==anchor.block_timestamp||provenance.configuration_sha256!==manifest.projection_sha256||provenance.confirmations!==anchor.confirmations||provenance.accounting_version!==7||provenance.finality!=='confirmation_depth_only'||provenance.protocol_finalized!==false||provenance.eip1898_require_canonical!==true)throw Error('Actual complete summary anchor differs');
    if(!same(p.lifecycle,protocol.lifecycle))throw Error('Actual complete summary lifecycle differs');
    if(!history||!Number.isSafeInteger(history.from_block)||history.from_block<0||history.from_block>anchor.block_number||!/^0x[0-9a-f]{64}$/.test(history.start_block_hash)||!/^0x[0-9a-f]{64}$/.test(history.start_parent_hash)||history.available!==true||history.through_block!==anchor.block_number||history.block_hash!==anchor.block_hash||history.minted_count!==1000||!Number.isSafeInteger(history.indexer_next_block)||history.indexer_next_block<=anchor.block_number)throw Error('Actual complete summary history unavailable');
    if(p.token_ids.some((id,i)=>raw(id)===0n||i&&raw(p.token_ids[i-1])>=raw(id))||sha(Buffer.from(p.token_ids.join(',')))!==p.inventory_sha256||!same(p.token_ids,proof.shares.map(([id])=>id)))throw Error('Actual complete summary full inventory differs');
    if(!p.summary||Object.keys(p.summary).sort().join()!=='claimable_eth_wei,lp_usd_18'||p.summary.lp_usd_18===null||p.summary.claimable_eth_wei===null)throw Error('Actual complete summary financial metrics unavailable');
    raw(p.summary.lp_usd_18);raw(p.summary.claimable_eth_wei);
    await api.provenance(provenance);return p;
  });
  const summaryProof=await stage('independent_complete_summary_raw_proof',()=>verifyCompleteSummary(api,manifest,anchor,proof,own));
  if(summaryProof.complete!==true||summaryProof.verified_NFTs!==1000)throw Error('Independent complete summary raw proof incomplete');
  const earned=await stage('earnings_1000_four_currencies',async()=>{
    const p=await api.walletAggregate(args.owner,anchor.block_number,0,controller.signal);
    if(p.kind!=='fixed_block_wallet_earnings_page'||p.count!==1000||p.verified_count!==1000||p.complete!==true||p.earnings_error!==null||p.token_ids.length!==1000||p.asset_count!==66||p.selected_asset_ids.length!==4||p.next_asset_offset!==4||p.wallet!==args.owner||p.provenance.block_hash!==anchor.block_hash||p.inventory_sha256!==own.inventory_sha256||!same(p.token_ids,own.token_ids))throw Error('Actual aggregate probe incomplete');
    if(p.token_ids.some((id,i)=>raw(id)===0n||i&&raw(p.token_ids[i-1])>=raw(id))||sha(Buffer.from(p.token_ids.join(',')))!==p.inventory_sha256)throw Error('Actual full inventory differs');
    const e=p.earnings;
    if(!e||e.scope!=='wallet'||!same(e.token_ids,p.token_ids)||e.window.after_timestamp_exclusive!==anchor.block_timestamp-86400||e.window.through_timestamp_inclusive!==anchor.block_timestamp)throw Error('Full-day exact earnings probe differs');
    api.validateEarnings(e,'wallet',assets.slice(0,4));await api.provenance(p.provenance);return p;
  });
  const identifier=own.token_ids[0];
  const card=await stage('one_card_detail',()=>api.nftAt(identifier,args.owner,anchor,controller.signal));
  const history=await stage('one_card_history',()=>api.nftEarningsAt(identifier,args.owner,anchor,controller.signal));
  if(card.position?.current_lp_value?.available!==true||history.available===false||history.all_time?.length!==66||history.last_24h?.length!==66||history.window.after_timestamp_exclusive!==anchor.block_timestamp-86400||history.window.through_timestamp_inclusive!==anchor.block_timestamp)throw Error('Actual card/history unavailable');
  await stage('independent_one_card_raw_proof',async()=>{
    const r=independentReader(api,manifest,anchor,proof),actual=await r.currentCard(identifier),prior=proof.cards_prefix[0];
    if(prior.token_id!==identifier||actual.lpValue.toString()!==card.position.current_lp_value.raw)throw Error('Actual independent card identity/value differs');
    for(const period of ['all_time','last_24h'])for(const row of history[period]){
      const currentLP=actual.lp[row.asset]??[0n,0n],oldLP=prior.lp[row.asset]?.map(raw)??[0n,0n];
      const currentRoyalty=actual.royalties[row.asset]??0n,oldRoyalty=prior.royalties[row.asset]===undefined?0n:raw(prior.royalties[row.asset]);
      const expected=period==='all_time'?[...currentLP,currentRoyalty]:[currentLP[0]-oldLP[0],currentLP[1]-oldLP[1],currentRoyalty-oldRoyalty];
      if(expected.some(n=>n<0n)||!['lp_individual','lp_collective','royalties'].every((name,i)=>raw(row[name+'_raw'])===expected[i]))throw Error('Actual independent complete card income differs');
    }
    return {complete:true,all66_currencies:true,current_RPC:r.counts(),prefix_reference_reused:true};
  });
  await stage('final_canonical_identity',async()=>{await api.provenance(anchor);await api.identity();return {canonical:true};});
  if(gets!==5||Date.now()<anchor.block_timestamp*1000||Date.now()>=(anchor.block_timestamp+120)*1000||performance.now()-started>=120000)throw Error('Final actual snapshot expired or future-dated');
  const costs=Object.fromEntries(stages.map(s=>[s.name,s.name==='protocol'?s.elapsed_ms:s.active_after_fetch_ms]));
  const selectedProofReserve=costs.independent_complete_summary_raw_proof+Math.max(pins.final_proof_reserve_ms,14*costs.independent_one_card_raw_proof);
  const estimate=costs.protocol+Math.max(1000,costs.complete_summary_1000)+17*Math.max(1000,costs.earnings_1000_four_currencies)+8*Math.max(1000,costs.one_card_detail)+8*Math.max(1000,costs.one_card_history)+costs.final_canonical_identity+selectedProofReserve;
  const currentAgeMs=Date.now()-anchor.block_timestamp*1000;
  const decision=currentAgeMs+estimate<120000?'FINITE_ESTIMATE_ONLY_REQUIRES_FULL_JOURNEY':estimate<120000?'NEW_FRESH_ANCHOR_REQUIRED':'DO_NOT_RUN_FULL_JOURNEY_OPTIMISE_FIRST';
  await save('RESULT.json',{schema:1,complete:true,scope:'Five actual R10 GETs including complete1000-NFT summary and independent raw truth; not full35-GET wallet/provider acceptance.',GETs:gets,RPCs:rpcs,stages,anchor,full_86400_verified:true,accounting_version:7,complete_wallet_summary_profile:1,nfts_in_aggregate:1000,descriptors:66,card_count:1,
    final_snapshot_age_ms:Date.now()-anchor.block_timestamp*1000,elapsed_ms:performance.now()-started,
    independent_complete_summary_raw_proof:summaryProof,forecast:{API_GETs:35,ownership_pages:1,complete_summary_requests:1,earnings_pages:17,cards:8,reviewed_minimum_final_proof_reserve_ms:pins.final_proof_reserve_ms,selected_proof_reserve_ms:selectedProofReserve,proof_reserve_basis:'Measured full1000-NFT independent summary proof PLUS at least reviewed reserve/14 times one-card current proof for eight cards and all scalar global/current/LP checks',estimated_journey_ms:estimate,same_anchor_age_at_forecast_ms:currentAgeMs,same_anchor_estimated_final_snapshot_age_ms:currentAgeMs+estimate,ideal_new_fresh_anchor_estimated_final_age_ms:estimate,decision,not_a_guarantee:true},
    manifest_sha256:sha(manifestRaw),literal_reference_sha256:sha(proofRaw),source_pins_sha256:args['pins-sha256'],signing_or_adoption:false,production_approved:false});
}catch(error){failure={kind:error.name,reason:String(error.message).slice(0,240)};await save('RESULT.json',{schema:1,complete:false,failure,GETs:gets,RPCs:rpcs,stages,elapsed_ms:performance.now()-started,production_approved:false});}
finally{clearTimeout(timer);controller.abort();await save('REQUESTS.json',observations);}
console.log(JSON.stringify({complete:failure===null,GETs:gets,RPCs:rpcs,failure,production_approved:false}));
if(failure)process.exitCode=1;
