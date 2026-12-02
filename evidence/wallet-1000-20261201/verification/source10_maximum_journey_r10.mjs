// NEW R10 complete-summary composition; actual current consumer/HTTP/RPC only.
import {readFile,open,mkdir,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';

const args={};
for(const item of process.argv.slice(2)){const at=item.indexOf('=');if(at<3||!item.startsWith('--'))throw Error('Use --name=value');const key=item.slice(2,at);if(key in args)throw Error('Duplicate argument');args[key]=item.slice(at+1);}
const keys=['website','manifest','pins','pins-sha256','owner','output','proof','module'];
if(Object.keys(args).length!==keys.length||keys.some(key=>!args[key]))throw Error('Exact reviewed journey arguments required');
const sha=value=>createHash('sha256').update(value).digest('hex');
const bounded=async(path,max)=>{const h=await open(path,'r');try{const bytes=Buffer.alloc(max+1);let n=0;while(n<bytes.length){const got=await h.read(bytes,n,bytes.length-n,null);if(!got.bytesRead)break;n+=got.bytesRead;}if(n>max)throw Error('Input exceeds reviewed bound');return bytes.subarray(0,n);}finally{await h.close();}};
const website=resolve(args.website),output=resolve(args.output);
if(website!=='/source-website'||resolve(args.module)!=='/tools/maximum_raw_proofs_r10.mjs'||![args.manifest,args.pins,args.proof,output].every(p=>resolve(p).startsWith('/work/'))||!/^0x[0-9a-f]{40}$/.test(args.owner))throw Error('Only owned source/tool/work paths allowed');
const pinRaw=await bounded(args.pins,1048576);if(!/^[0-9a-f]{64}$/.test(args['pins-sha256'])||sha(pinRaw)!==args['pins-sha256'])throw Error('External journey pins differ');
const pins=JSON.parse(pinRaw);
if(sha(await readFile(new URL(import.meta.url)))!==pins.journey_script_sha256||sha(await bounded(args.module,65536))!==pins.proof_module_sha256||sha(await bounded('/tools/maximum_capture.mjs',65536))!==pins.capture_module_sha256)throw Error('Reviewed journey/proof/capture source differs');
if(Object.keys(pins.website_source_sha256).length!==26)throw Error('Complete reviewed website source map required');
for(const [name,digest]of Object.entries(pins.website_source_sha256)){if(name.startsWith('/')||name.includes('..')||sha(await readFile(join(website,name)))!==digest)throw Error('Website source differs');}
const manifestRaw=await bounded(args.manifest,2*1048576),proofRaw=await bounded(args.proof,1048576);
if(sha(manifestRaw)!==pins.manifest_sha256||sha(proofRaw)!==pins.literal_reference_sha256)throw Error('Actual manifest/independent reference differs');
const manifest=JSON.parse(manifestRaw),proof=JSON.parse(proofRaw),origin=new URL(pins.origin),rpcURL=new URL(manifest.rpc_url);
if(origin.href!=='http://127.0.0.1:19729/'||rpcURL.href!=='http://127.0.0.1:19727/'||manifest.environment!=='rehearsal'||manifest.schema!==5||manifest.source_profile!==10||manifest.chain_id!==4663||manifest.max_age_seconds!==120||manifest.wallet_summary_profile!==1||proof.owner!==args.owner||proof.source_generation_sha256!==pins.source_generation_sha256)throw Error('Exact isolated current maximum profile required');
await mkdir(output,{recursive:false});
const save=async(name,value)=>{const raw=JSON.stringify(value,null,2)+'\n';if(Buffer.byteLength(raw)>1048576)throw Error('Evidence exceeds one MiB');await writeFile(join(output,name),raw,{flag:'wx'});};
const {DeploymentAPI}=await import(pathToFileURL(join(website,'deployment-api.js')).href);
const {Source10Profile}=await import(pathToFileURL(join(website,'deployment-source10.js')).href);
const {verifyFinal}=await import(pathToFileURL(args.module).href);
const {captureMaximum}=await import('file:///tools/maximum_capture.mjs');
const started=performance.now(),abort=new AbortController(),timer=setTimeout(()=>abort.abort(),120000),observations=[];
const realFetch=globalThis.fetch.bind(globalThis);let gets=0,rpcs=0,failure=null;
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
  if(abort.signal.aborted||performance.now()-started>=120000)throw Error('Maximum journey deadline exceeded');
  const endpoint=new URL(url),begin=performance.now(),isRPC=endpoint.href===rpcURL.href;
  if(isRPC){
    if(options.method!=='POST'||++rpcs>2048)throw Error('Readonly RPC budget exceeded');
    const body=JSON.parse(options.body);if(Object.keys(body).sort().join()!=='id,jsonrpc,method,params'||!['eth_chainId','eth_blockNumber','eth_getBlockByNumber','eth_getCode','eth_call','eth_getBalance'].includes(body.method))throw Error('Unexpected or mutable RPC');
    observations.push({kind:'RPC',method:body.method,started_ms:begin-started});
  }else{
    if(endpoint.origin!==origin.origin||options.method!=='GET'||!endpoint.pathname.startsWith(manifest.api_prefix+'/v1/')||++gets>35)throw Error('Unexpected API request or maximum GET budget exceeded');
    observations.push({kind:'API',path:endpoint.pathname,started_ms:begin-started});
  }
  const row=observations.at(-1),signal=options.signal?AbortSignal.any([options.signal,abort.signal]):abort.signal;
  const response=await realFetch(url,{...options,signal});row.status=response.status;row.headers_elapsed_ms=performance.now()-begin;
  if(response.status!==200){await failureMetadata(response,row);throw Error('Actual maximum response unavailable');}
  const length=response.headers.get('content-length');if(length!==null){if(!/^[0-9]+$/.test(length)||Number(length)>1048576)throw Error('Actual response exceeds unchanged one MiB bound');row.wire_content_length=Number(length);}
  return response;
};
try{
  const api=new DeploymentAPI(manifest,{origin:origin.origin,fetcher});
  if(!(api.native instanceof Source10Profile)||api.identity!==DeploymentAPI.prototype.identity||api.provenance!==DeploymentAPI.prototype.provenance)throw Error('Normal Source10 authentication was replaced');
  const result=await api.portfolio(args.owner,0),{protocol,financials,nfts}=result;
  if(protocol.wallet_view_profile!==2||protocol.complete_wallet_summary_profile!==1||protocol.fixed_block_nft_view_profile!==1||!financials||financials.inventory.count!==1000||financials.inventory.complete!==true||financials.earnings_error!==null||!financials.earnings||nfts.length!==8||gets!==35)throw Error('Genuine complete1000/66/eight-card view unavailable');
  const anchor=protocol.provenance;
  if(financials.earnings.all_time.length!==66||financials.earnings.last_24h.length!==66||financials.earnings.window.after_timestamp_exclusive!==anchor.block_timestamp-86400||financials.earnings.window.through_timestamp_inclusive!==anchor.block_timestamp)throw Error('Complete wallet lost a currency or full day');
  for(const [i,nft]of nfts.entries()){
    if(nft.token_id!==financials.inventory.token_ids[i]||nft.owner!==args.owner||nft.provenance.block_hash!==anchor.block_hash||nft.provenance.block_number!==anchor.block_number||nft.provenance.block_timestamp!==anchor.block_timestamp||nft.earnings?.available!==true||nft.earnings.all_time.length!==66||nft.earnings.last_24h.length!==66||nft.earnings.window.after_timestamp_exclusive!==anchor.block_timestamp-86400||nft.earnings.window.through_timestamp_inclusive!==anchor.block_timestamp)throw Error('Card anchor or full66-currency/day earnings differs');
    api.validateEarnings(nft.earnings,'nft');
  }
  const consumerCompletedMs=performance.now()-started;
  const independent=await verifyFinal(api,manifest,anchor,proof,financials,nfts);
  // Evidence only: lossless bounded JSON parts, including a large wallet.
  // Every original serialized field/order is read back and hash-reconstructed.
  const capture=await captureMaximum(output,result);
  await api.provenance(anchor);await api.identity();
  const age=Date.now()-anchor.block_timestamp*1000,elapsed=performance.now()-started;
  if(age<0||age>=120000||elapsed>=120000||gets!==35||!independent.complete||!independent.complete_summary?.complete||independent.complete_summary.verified_NFTs!==1000)throw Error('Final actual snapshot/deadline/independent proof failed');
  await save('RESULT.json',{schema:1,complete:true,scope:'Actual isolated genuine normal F6 1000-NFT/66-descriptor/eight-card Source10 composition. Controlled feeds/VRF/seeded liquidity; not production provider, maximum lineage, concurrency or service adoption qualification.',
    actual_native_profile:'Source10Profile',complete_wallet_summary_profile:1,NFTs:1000,descriptors:66,cards:8,full_window_seconds:86400,
    API_GETs:gets,RPCs:rpcs,consumer_completed_ms:consumerCompletedMs,elapsed_ms:elapsed,final_snapshot_age_ms:age,anchor,
    all_cards_original_wallet_anchor:true,independent_final_current_proof:independent,evidence_capture:capture,
    manifest_sha256:sha(manifestRaw),literal_reference_sha256:sha(proofRaw),source_pins_sha256:args['pins-sha256'],
    source_generation_sha256:pins.source_generation_sha256,signing_or_submission:false,existing_environment_adoption:false,production_approved:false});
}catch(error){failure={kind:error.name,reason:String(error.message).slice(0,240)};await save('RESULT.json',{schema:1,complete:false,failure,API_GETs:gets,RPCs:rpcs,elapsed_ms:performance.now()-started,production_approved:false});}
finally{clearTimeout(timer);abort.abort();await save('REQUESTS.json',observations);}
console.log(JSON.stringify({complete:failure===null,API_GETs:gets,RPCs:rpcs,failure,production_approved:false}));
if(failure)process.exitCode=1;
