// Scope: private, deterministic V12 DTOs. No service or chain connection.
import {isDeepStrictEqual} from 'node:util';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';

const [site,folder,drafts,out]=process.argv.slice(2);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const mod=name=>import(pathToFileURL(resolve(site,'v12',name+'.js')));
const {chromium}=createRequire(import.meta.url)('playwright');
const {inventory,imageName}=await mod('art');
const {V12Reader,ZERO}=await mod('reader');
const {confirmedReview,intent}=await mod('prepare');

const bytes=readFileSync(join(folder,'private.json')), manifest=readFileSync(join(folder,'pins.json'));
assert.equal(sha(manifest),'ee1108b6281244c9e07b2a6c5feca02889531353b2ea313ed709d48ae42ce508');
const {pin,sha256}=JSON.parse(manifest);
assert.equal(sha(bytes),sha256);
const {responses,expected,startedAt}=JSON.parse(bytes);
const {artwork,owner,...release}=pin;
const generated=inventory(release);
assert.deepEqual(generated,artwork);
const now=1000*startedAt;
assert.equal(sha(readFileSync(drafts)),'cd5e08dac49b77383c61768343b76a4250c99f17fcbea6df16a85e24113f95db');
const inputs=JSON.parse(readFileSync(drafts));
assert.deepEqual(inputs.map(x=>x.name),['activation','approval','growth','lp','royalty']);
const snap=await new V12Reader(path=>structuredClone(responses[path]),()=>now).load({...pin,artwork:generated});
assert.deepEqual(snap.ids,expected.ids);
assert.equal(snap.lp,2500n*10n**18n*1000n);
assert.equal(snap.native,72n*1000n+16n*BigInt(expected.totalWeight));
function income(rows,n,w) {
  for(const [key,lp,royalty] of [['all',72,16],['day',54,9]]){
    assert.equal(rows[key].length,66);
    for(const [i,r] of rows[key].entries()){
      assert.equal(r.asset,pin.assets[i].address);
      assert.equal(r.lp,r.individual+r.collective);
      assert.equal(r.lp,BigInt(pin.lpAssets.includes(r.asset)?n*lp:0));
      assert.equal(r.royalties,BigInt(pin.royaltyAssets.includes(r.asset)?w*royalty:0));
      assert.equal(r.price,null);
    }
  }
}
income(snap.earned,1000,expected.totalWeight);
for(const [i,c] of snap.cards.entries()){
  assert.deepEqual([c.id,c.ordinal,c.weight],expected.cards[i]);
  income(c.earned,1,c.weight);
  for(const r of c.balances.lp)assert.equal(r.amount,72n);
  for(const r of c.balances.royalties)assert.equal(r.amount,16n*BigInt(c.weight));
}
for (const c of snap.cards){
  assert.equal(c.legs.length,2);
  assert.equal(c.main,'123');
  assert(c.shares>0n);
}
// Separate one-card DOM model. GET rows here are purpose-built UI doubles,
// never an observed deployment. POST responses come from the Python handlers.
function actionModel(rows,active,advance=true) {
  const d=rows[0].response,a=d.provenance, claim=rows[3].response.provenance;
  const id=d.token_id,info=generated[id],holder=rows[0].request.wallet;
  const conf=a.deployment_configuration_sha256;
  assert.equal(claim.configuration_sha256,conf);
  const review={pool:d.pool_id,fingerprint:d.contribution_policy.fingerprint,lossBps:d.execution_limit_bps,
    entry:{identity:a.activation_configuration_sha256,target:rows[0].entry,fees:rows[0].fees},
    claim:{identity:claim.transaction_configuration_sha256,target:rows[3].router,fees:rows[3].fees}};
  const model={...release,configuration:conf,review};
  const b=advance?98:99,t=advance?3998:4000,h=advance?'0x'+sha('earlier UI view'):a.block_hash;
  const anchor={...a,block_number:b,block_hash:h,block_timestamp:t,configuration_sha256:conf,finality:'confirmation_depth_only',
    deployment_block:claim.deployment_block,deployment_block_hash:claim.deployment_block_hash};
  const life=responses['/v1/protocol'].lifecycle;
  const common={chain_id:pin.chain,lifecycle:life,provenance:anchor};
  const routes={'/v1/protocol':{...responses['/v1/protocol'],...common}};
  const prefix='/v1/wallets/'+holder;
  const ids={token_ids:[id],count:1,inventory_sha256:sha(id),wallet:holder};
  const summary=responses[prefix+'/summary-all/99'];
  const history={...summary.history,through_block:b,block_hash:h,minted_count:info.ordinal};
  const lp=rows[3].response.claim_operations[0],royalty=rows[4].response.claim_operations[0];
  const usd=active?(advance?'100000000000000000000':rows[2].response.current_attached_value.usd_18):'0';
  routes[prefix+'/summary-all/'+b]={...summary,...common,...ids,verified_count:1,history,
    summary:{lp_usd_18:usd,claimable_eth_wei:active?lp.view_raw:'0'}};
  const suffix='/at/'+b+'/'+h;
  const nft='/v1/nfts/'+id, template='/v1/nfts/'+snap.ids[0];
  function earnings(source){
    const row=structuredClone(source);
    row.provenance={...anchor,epochs:[{controller:pin.access,activation_cutoff:null,history}]};
    row.window={after_timestamp_exclusive:t-86400,through_timestamp_inclusive:t};
    for(const period of [row.all_time,row.last_24h])for(const asset of period){
      zeroIncome(asset);
      if(active && asset.asset===lp.asset)asset.lp_individual_raw=lp.view_raw;
      if(active && asset.asset===royalty.asset)asset.royalties_raw=royalty.view_raw;
      if(asset.lp_individual_raw!=='0')asset.usd_at_current_price_18.lp_individual=null;
      if(asset.royalties_raw!=='0')asset.usd_at_current_price_18.royalties=null;
    }
    return row;
  }
  for(let offset=0;offset<66;offset+=4){
    const key=prefix+'/aggregate/'+b+'/'+offset, orig=responses[prefix+'/aggregate/99/'+offset];
    routes[key]={...orig,...common,...ids,history,verified_count:1,
      earnings:{...earnings(orig.earnings),...ids}};
  }
  const original='/at/99/'+a.block_hash;
  const item=structuredClone(responses[template+original]);
  Object.assign(item,common,{token_id:id,mint_ordinal:info.ordinal,traits:info.traits});
  Object.assign(item.royalty_reporting.opening,{mint_end:300,claims_open_at:3900,claims_open:true});
  item.previously_claimed={available:false};
  const pos=item.position;
  Object.assign(pos,{activated:active,status:active?'active':'dormant',evolution:active?'activated':'dormant',
    royalty_weight:active?['Commun','Rare','Legendary'].indexOf(info.traits.rarity)+1:0});
  pos.current_lp_value.raw=usd;
  if(!active)Object.assign(pos,{shares_raw:'0',local_custody:null});
  for(const [key,op] of [['lp',lp],['royalties',royalty]])for(const balance of item.claimable[key])
    balance.raw=active && balance.asset===op.asset?op.view_raw:'0';
  routes[nft+suffix]=item;
  routes[nft+'/earnings'+suffix]={...earnings(responses[template+'/earnings'+original]),token_id:id};
  const latest=structuredClone(item);
  Object.assign(latest.provenance,{block_number:99,block_hash:a.block_hash,block_timestamp:4000});
  if(active) latest.position.current_lp_value.raw=rows[2].response.current_attached_value.usd_18;
  routes[nft+original]=latest;
  return {routes,model,id,t,latest:nft+original,early:nft+suffix};
}
function zeroIncome(r){
  for(const k of ['lp_individual','lp_collective','royalties']){
    r[k+'_raw']='0';
    r.usd_at_current_price_18[k]='0';
  }
}
const checks=[],refused=[];
async function check(index,advance,change=()=>{},failure){
  const m=actionModel(inputs,index>=2,advance);
  const p={...m.model,owner,artwork:generated};
  const s=await new V12Reader(path=>m.routes[path],()=>4002000).load(p);
  const frozen=structuredClone(s);
  const {request:b,response}=inputs[index], c=s.cards[0], op=b.claims?.[0];
  const q=intent(p,s,c,b.source_asset??op.asset,op?(op.royalty?'royalties':'lp'):'contribute',index===2?'5':'100');
  assert.deepEqual(q.body,b);
  const d=structuredClone(response),abort=new AbortController(),calls=[];
  const lab={d,old:m.routes[m.early],next:m.routes[m.latest],time:4002};
  change(lab);
  const read=async (path,signal,body)=>{
    assert.equal(body,undefined);
    assert.equal(signal,abort.signal);
    calls.push(path);
    if(lab.cancel)abort.abort();
    if(lab.expire)lab.time=4060;
    if(lab.unavailable)throw new Error('canonical read unavailable');
    return m.routes[path];
  };
  const get=()=>confirmedReview(p,s,c,q,d,read,abort.signal,()=>lab.time);
  if(failure){
    await assert.rejects(get(),failure);
    refused.push(change.name);
  } else {
    const view=await get();
    assert.equal(view.block,99);
    assert.equal(view.until,4060);
    assert.equal(view.value,q.value);
    assert.deepEqual(calls,advance?[m.early,m.latest]:[]);
    checks.push([inputs[index].name,s.block,view.block,calls.length,change.name||'current']);
  }
  assert.deepEqual(s,frozen);
}
for(const i of inputs.keys())for(const advance of [false,true])await check(i,advance);
function noQuote(x){
  const pos=x.next.position;
  pos.evolution_value_available=false;
  pos.current_lp_value={...pos.current_lp_value,available:false,raw:null};
}
// A manual claim can proceed without a USD valuation. Never infer a zero LP.
await check(3,true,noQuote);
await check(4,true,noQuote);
for(const [i,change,error] of [
  [2,function missingQuote(x){noQuote(x);x.d.current_attached_value.usd_18='null';},/unavailable attached/],
  [2,function wrongBasis(x){x.d.current_attached_value.includes_attributed_idle_and_compound=false;},/attached value/],
  [2,function changedMain(x){
    const c=x.next.position.local_custody;
    c.lp_token_id=c.portfolio.main_lp_token_id='124';
    c.portfolio.secondary_lp_token_id='123';
  },/position changed/],
  [2,function substitutedMain(x){
    const l=x.d.liquidity_context;
    l.lp_token_id=l.portfolio.main_lp_token_id='124';
    l.portfolio.secondary_lp_token_id='123';
    l.lower_tick=20;
    l.upper_tick=80;
  },/growth position changed/],
  [0,function prior(x){x.d.provenance.block_number=97;},/preview anchor/],
  [1,function fork(x){x.d.provenance.block_number=98;},/preview anchor/],
  [2,function malformed(x){x.d.provenance.block_hash=['0x'+sha('bad')];},/preview anchor/],
  [0,function olderTime(x){x.d.provenance.block_timestamp=3997;},/preview anchor/],
  [1,function wrongFee(x){x.d.network_gas.price_wei='0';},/network fee/],
  [0,function tooShallow(x){x.d.provenance.observed_head=98;},/head/],
  [3,function reorg(x){x.old.provenance.block_hash=x.next.provenance.block_hash;},/anchor identity/],
  [2,function changedValue(x){x.old.position.current_lp_value.raw='1';},/original NFT/],
  [0,function wrongNetwork(x){x.next.chain_id=42;},/lifecycle/],
  [3,function changedDeployment(x){x.next.provenance.deployment_block=9;},/deployment block/],
  [1,function drift(x){x.next.provenance.configuration_sha256=sha('different');},/anchor identity/],
  [4,function sale(x){x.next.owner=ZERO;},/NFT identity/],
  [2,function staleValue(x){x.next.position.current_lp_value.raw='1';},/attached value/],
  [2,function shares(x){const p=x.next.position;p.local_custody.share_numerator_raw=p.shares_raw='1';},/position changed/],
  [2,function replaced(x){x.next.position.local_custody.portfolio.physical_legs[1].tick_upper++;},/position changed/],
  [2,function wrongPool(x){x.d.liquidity_context.portfolio.pool_id='0x'+sha('pool');},/growth position/],
  [2,function differentLeg(x){x.d.liquidity_context.portfolio.physical_legs[0].tick_upper++;},/growth position/],
  [3,function paid(x){x.next.claimable.lp.find(a=>a.raw!=='0').raw='0';},/claim balance/],
  [4,function lostRoyalty(x){x.next.claimable.royalties.find(a=>a.raw!=='0').raw='0';},/claim balance/],
  [1,function pause(x){x.next.lifecycle={...x.next.lifecycle,paused:true};},/lifecycle/],
  [0,function cancelled(x){x.cancel=true;},/abort/i],
  [2,function expired(x){x.expire=true;},/expired preview/],
  [3,function unavailable(x){x.unavailable=true;},/canonical read unavailable/],
  [4,function elapsed(x){x.time=4118;},/expired portfolio/]
])await check(i,true,change,error);

const base='http://127.0.0.1:48971';
const options={headless:true,args:['--disable-background-networking']};
if(process.env.POPL_CHROME)options.executablePath=process.env.POPL_CHROME;
const browser=await chromium.launch(options);
const errors=[],unexpected=[],profiles=[];
const fixtureFiles=['app.js','portfolio.css','reader.js','index.html','release.js','catalog.js','prepare.js','art.js','transport.js'];
const images=new Set(snap.cards.flatMap(c=>['dormant','activated','enhanced','singularity','lp_exited'].map(stage=>imageName({...c,stage}))));
const sources=Object.fromEntries([...fixtureFiles.map(n=>'v12/'+n),'deployment-source9.js'].map(n=>[n,sha(readFileSync(join(site,n)))]));
try {
  const page=await browser.newPage({serviceWorkers:'block',viewport:{width:1280,height:875}});
  page.setDefaultTimeout(7500);
  await page.addInitScript(()=>{Date.now=()=>4002000;});
  page.on('pageerror',e=>errors.push(e.name));
  let model,refuse=false;
  const posts=[],proofs=[];
  await page.route('**/*',async route=>{
    const req=route.request(), url=new URL(req.url()), path=url.pathname;
    if(url.origin===base && !url.search){
      if(req.method()==='GET'){
        if(path==='/v12/release.js')
          return route.fulfill({contentType:'text/javascript',body:'export const RELEASE='+JSON.stringify(model.model)});
        if(Object.hasOwn(model.routes,path)){
          const dto=structuredClone(model.routes[path]);
          if(path===model.latest || path===model.early)proofs.push(path);
          if(refuse && path===model.latest)dto.owner=ZERO;
          return route.fulfill({json:dto});
        }
        if((path.startsWith('/assets/nfts/') && images.has(path.slice(13)))||Object.hasOwn(sources,path.slice(1)))
          return route.fulfill({path:join(site,path)});
      }
      if(req.method()==='POST'){
        const row=inputs.find(r=>isDeepStrictEqual(r.request,req.postDataJSON()));
        if(row && path===(row.request.action==='claim'?'/v1/transactions/prepare':'/v1/activation/prepare')){
          posts.push(row.name);
          return route.fulfill({json:row.response});
        }
      }
    }
    unexpected.push(req.method());
    return route.abort();
  });
  for(const active of [false,true]){
    model=actionModel(inputs,active);
    images.add(imageName({...generated[model.id],stage:active?'activated':'dormant'}));
    await page.goto(base+'/v12/index.html');
    await page.locator('#owner').fill(owner);
    await page.locator('#submit').click();
    const card=page.locator('article');
    await card.locator('img').waitFor();
    for(const i of (active?[2,3,4,3]:[0,1])){
      refuse=i===3 && posts.includes('lp');
      const form=i>=3?card.locator('form').first():card.locator('form').last();
      await form.locator('select').selectOption({index:i>=3?i-3:i===0?0:1});
      if(i<3)await form.locator('input').fill(i===2?'5':'100');
      proofs.length=0;
      const before=posts.length;
      await form.locator('button').click();
      await page.waitForFunction(()=>document.querySelector('.preview').textContent.includes('Nothing sent'));
      const message=await card.locator('.preview').textContent();
      assert.deepEqual(posts.slice(before),[inputs[i].name]);
      assert.deepEqual(proofs,[model.early,model.latest]);
      assert.equal(await card.locator('.pill').textContent(),active?'Activated':'Dormant');
      if(refuse){
        assert.match(message,/Preview unavailable/);
        assert.doesNotMatch(message,/Preview block|LP reward claim/);
      }else{
        assert.match(message,[/Activate NFT/,/Approval only/,/Grow attached LP/,/LP reward claim/,/Royalty claim/][i]);
        assert(message.includes('Portfolio block98') && message.includes('Preview block99'));
      }
      profiles.push(refuse?'changed owner refused':inputs[i].name);
    }
  }
  assert.deepEqual(errors,[]);
  assert.deepEqual(unexpected,[]);
  const receipt={schema:1,fixture_sha256:sha(bytes),pins_sha256:sha(manifest),website_sha256:sources,
    drafts_sha256:sha(readFileSync(drafts)),checks,refused,browser:browser.version(),profiles,
    portfolio:{ids:snap.ids.length,cards:snap.cards.length,assets:snap.earned.all.length,window_seconds:86400},
    scope:'Pinned synthetic preparations at block 99. Modelled GETs at 98 and 99. Isolated browser with intercepted requests.',
    signing:false,production_approved:false,public_requests:0};
  writeFileSync(out,JSON.stringify(receipt,null,2)+'\n',{flag:'wx'});
  console.log(checks.length,'reviews',refused.length,'refusals',profiles);
} finally { await browser.close(); }
