// NEW capability/wire controls only. Synthetic DTO/RPC fixtures are not EVM,
// provider, full-wallet HTTP/120s, scheduler or production acceptance.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {DeploymentAPI} from '../../../../aaa-website/deployment-api.js';
import {SOURCE10_CANONICAL_SCHEMA} from '../../../../aaa-website/deployment-source10.js';
import {WalletReadGate} from '../../../../aaa-website/deployment-wallet-view.js';
import {source10APISetup} from '../../../../aaa-website/tests/helpers/source10-api-fixture.mjs';
const address=n=>'0x'+BigInt(n).toString(16).padStart(40,'0');
const hash=n=>'0x'+BigInt(n).toString(16).padStart(64,'0');
const digest=ids=>createHash('sha256').update(ids.join(','),'ascii').digest('hex');
const OWNER=address(30),N=99,T=100000;
function protocolFixture({optIn=false,cap,view=2}={}){
  const s=source10APISetup('active_single');
  if(optIn)s.m.wallet_summary_profile=1;
  s.f.outputs.protocol.wallet_view_profile=view;
  if(cap===undefined)delete s.f.outputs.protocol.complete_wallet_summary_profile;
  else s.f.outputs.protocol.complete_wallet_summary_profile=cap;
  s.api=new DeploymentAPI(s.m,{origin:'http://127.0.0.1:4190',reader:s.reader,fetcher:s.fetcher,clock:()=>s.now});
  let monotonic=0;
  s.api.readGate=new WalletReadGate({clock:()=>monotonic,sleep:async ms=>{monotonic+=ms;s.now+=ms;}});
  return s;
}
function summaryFixture({count=17,lp='123456789012345678901234567890',eth='98765432109876543210'}={}){
  const ids=Array.from({length:count},(_,i)=>((1n<<200n)+BigInt(i+1)).toString());
  const assets=[{address:address(0),symbol:'ETH',decimals:18},{address:address(20),symbol:'ZZZ',decimals:18}];
  const manifest={schema:5,source_profile:10,mint_integration_version:2,accounting_version:7,
    canonical_schema:SOURCE10_CANONICAL_SCHEMA,wallet_summary_profile:1,chain_id:31337,
    deployment_block:1,confirmations:2,max_age_seconds:120,projection_sha256:'a'.repeat(64),
    contracts:{nft:{address:address(2)},access:{address:address(1)}},reward_assets:assets};
  const anchor={block_number:N,block_hash:hash(N),block_timestamp:T,observed_head:N+1,confirmations:2,
    configuration_sha256:manifest.projection_sha256,accounting_version:7,
    finality:'confirmation_depth_only',protocol_finalized:false,eip1898_require_canonical:true};
  const lifecycle={state:'operating',new_economic_work_available_by_lifecycle:true,lp_exit_started:false};
  const history={available:true,from_block:1,start_block_hash:hash(1),start_parent_hash:hash(2),
    through_block:N,block_hash:hash(N),minted_count:count,indexer_next_block:N+2};
  const common={schema:1,chain_id:manifest.chain_id,wallet:OWNER,nft_contract:manifest.contracts.nft.address,
    count,token_ids:ids,inventory_sha256:digest(ids),lifecycle,history,provenance:anchor};
  const summary={...structuredClone(common),kind:'fixed_block_complete_wallet_summary',available:true,
    verified_count:count,complete:true,summary:{lp_usd_18:count?lp:'0',claimable_eth_wei:count?eth:'0'}};
  const currencies={asset_offset:0,asset_chunk_size:4,asset_count:2,asset_ids:assets.map(a=>a.address),
    selected_asset_ids:assets.map(a=>a.address),asset_inventory_sha256:digest(assets.map(a=>a.address)),next_asset_offset:null};
  const unavailable={...structuredClone(common),...currencies,kind:'fixed_block_wallet_earnings_page',
    available:true,verified_count:0,complete:false,earnings:null,earnings_error:'earnings_unavailable'};
  const s={manifest,anchor,lifecycle,summary,unavailable,paths:[],now:T*1000};
  const api=Object.create(DeploymentAPI.prototype);s.api=api;
  Object.assign(api,{manifest,clock:()=>s.now,revision:0,active:null});
  api.reader={async request({method,params=[]}){
    if(method==='eth_blockNumber')return '0x'+(N+1).toString(16);
    if(method==='eth_getBlockByNumber'&&params[0]==='0x'+N.toString(16))return {number:'0x'+N.toString(16),hash:hash(N),timestamp:'0x'+T.toString(16)};
    throw Error('Unexpected synthetic summary RPC');
  }};
  api.native={async verify(block){assert.deepEqual(block,{blockHash:hash(N),requireCanonical:true});}};
  api.identity=async()=>{};
  api.request=async path=>{
    s.paths.push(path);
    if(path===`/v1/wallets/${OWNER}/summary-all/${N}`)return structuredClone(s.summary);
    if(path===`/v1/wallets/${OWNER}/aggregate/${N}/0`)return structuredClone(s.unavailable);
    throw Error('Unexpected route; old page fallback is forbidden');
  };
  return s;
}

test('NEW omitted manifest ignores unused unknown advertised summary capability',async()=>{
  const s=protocolFixture({cap:2});
  const p=await s.api.protocol();assert.equal(p.complete_wallet_summary_profile,2);assert.equal(p.wallet_view_profile,2);
  assert.equal(s.calls.filter(c=>c.path?.includes('/summary-all/')).length,0);
});
test('NEW opted Source10 accepts exact orthogonal capability without profile3',async()=>{
  const s=protocolFixture({optIn:true,cap:1});
  const p=await s.api.protocol();assert.equal(p.complete_wallet_summary_profile,1);assert.equal(p.wallet_view_profile,2);
});
test('NEW opted Source10 rejects missing zero unknown and wrong-type capability',async()=>{
  for(const cap of [undefined,0,2,'1',true]){
    const s=protocolFixture({optIn:true,cap});await assert.rejects(s.api.protocol(),/capability/);
    assert.equal(s.calls.some(c=>c.path?.includes('/summary-all/')),false);
  }
});
test('NEW opted summary requires original aggregate profile2 and exact manifest selector',async()=>{
  for(const view of [null,1,3]){
    const s=protocolFixture({optIn:true,cap:1,view});await assert.rejects(s.api.protocol(),/capability/);
  }
  const s=protocolFixture();s.m.wallet_summary_profile=2;
  assert.throws(()=>new DeploymentAPI(s.m,{origin:'http://127.0.0.1:4190',reader:s.reader,fetcher:s.fetcher}),/summary profile/);
});
test('NEW route uses reviewed zero start and refuses invalid or unselected inputs',async()=>{
  const s=summaryFixture(),api=s.api;api.manifest={...s.manifest,deployment_block:0};
  let seen;api.request=async path=>{seen=path;return {};};
  await api.walletCompleteSummary(OWNER,0);assert.equal(seen,`/v1/wallets/${OWNER}/summary-all/0`);
  api.manifest={...s.manifest,deployment_block:31};
  assert.throws(()=>api.walletCompleteSummary(OWNER,30),/request/);
  assert.throws(()=>api.walletCompleteSummary(address(0),N),/request/);
  assert.throws(()=>api.walletCompleteSummary(OWNER,Number.MAX_SAFE_INTEGER+1),/request/);
  api.manifest={...s.manifest};delete api.manifest.wallet_summary_profile;
  assert.throws(()=>api.walletCompleteSummary(OWNER,N),/request/);
});
test('NEW full summary assembles1000 wide IDs and independent exact totals without old pages',async()=>{
  const s=summaryFixture({count:1000});
  const value=await s.api.walletView(OWNER,s.anchor,{profile:2,summaryProfile:1,lifecycle:s.lifecycle});
  assert.equal(value.inventory.count,1000);assert.equal(value.inventory.token_ids.length,1000);
  assert.equal(value.inventory.inventory_sha256,digest(value.inventory.token_ids));
  assert.equal(value.totals.lp_usd_18,s.summary.summary.lp_usd_18);
  assert.equal(value.totals.claimable_eth_wei,s.summary.summary.claimable_eth_wei);
  assert.equal(value.earnings,null);assert.equal(s.paths.length,2);
  assert.equal(s.paths.some(path=>path.includes('/view/')),false);
});
test('NEW full summary preserves empty and independently unavailable metrics',async()=>{
  for(const count of [0,1,16,17])for(const missing of [null,'LP','ETH']){
    const s=summaryFixture({count});
    if(missing==='LP')s.summary.summary.lp_usd_18=null;
    if(missing==='ETH')s.summary.summary.claimable_eth_wei=null;
    const value=await s.api.walletView(OWNER,s.anchor,{profile:2,summaryProfile:1,lifecycle:s.lifecycle});
    assert.equal(value.totals.lp_usd_18,s.summary.summary.lp_usd_18);
    assert.equal(value.totals.claimable_eth_wei,s.summary.summary.claimable_eth_wei);
  }
});
test('NEW complete summary rejects malformed selection canonical identity and whole-unit totals',async()=>{
  const changes=[s=>s.summary.verified_count--,s=>s.summary.complete=false,
    s=>s.summary.token_ids.pop(),s=>s.summary.token_ids[1]=s.summary.token_ids[0],
    s=>s.summary.token_ids.reverse(),s=>s.summary.token_ids[0]='01',
    s=>s.summary.inventory_sha256='0'.repeat(64),s=>s.summary.offset=0,
    s=>s.summary.asset_offset=0,s=>s.summary.wallet=address(31),
    s=>s.summary.provenance.block_hash=hash(100),s=>s.summary.history.through_block--,
    s=>s.summary.history.available=false,s=>s.summary.provenance.configuration_sha256='b'.repeat(64),
    s=>s.summary.lifecycle.new_economic_work_available_by_lifecycle=false,
    s=>s.summary.summary.lp_usd_18=1,s=>s.summary.summary.claimable_eth_wei='-1',
    s=>s.summary.summary.lp_usd_18=(1n<<256n).toString(),s=>s.summary.summary.partial=true];
  for(const change of changes){
    const s=summaryFixture();change(s);
    await assert.rejects(s.api.walletView(OWNER,s.anchor,{profile:2,summaryProfile:1,lifecycle:s.lifecycle}));
    assert.equal(s.paths.some(path=>path.includes('/view/')),false);
  }
  const empty=summaryFixture({count:0});empty.summary.summary.claimable_eth_wei='1';
  await assert.rejects(empty.api.walletView(OWNER,empty.anchor,{profile:2,summaryProfile:1,lifecycle:empty.lifecycle}),/Empty wallet/);
});
test('NEW opted summary failure never falls back to original ownership pages',async()=>{
  const s=summaryFixture(),original=s.api.request,error=Object.assign(Error('synthetic unavailable'),{status:503,apiCode:'service_busy'});
  s.api.request=async path=>{if(path.includes('/summary-all/')){s.paths.push(path);throw error;}return original(path);};
  await assert.rejects(s.api.walletView(OWNER,s.anchor,{profile:2,summaryProfile:1,lifecycle:s.lifecycle}),actual=>actual===error);
  assert.equal(s.paths.length,1);
});
