// Scope: private, deterministic V12 DTOs. No service or chain connection.
import {isDeepStrictEqual} from 'node:util';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {performance} from 'node:perf_hooks';
const [site,folder,drafts,out]=process.argv.slice(2);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const mod=name=>import(pathToFileURL(resolve(site,'v12',name+'.js')));
const {chromium}=createRequire(import.meta.url)('playwright');
const {inventory,imageName}=await mod('art');
const {V12Reader,ZERO}=await mod('reader');
const {amount,review,intent}=await mod('prepare');
const {decode}=await mod('transport');
const bytes=readFileSync(join(folder,'private.json')), manifest=readFileSync(join(folder,'pins.json'));
assert.equal(sha(manifest),'ee1108b6281244c9e07b2a6c5feca02889531353b2ea313ed709d48ae42ce508');
const {pin,sha256}=JSON.parse(manifest);
assert.equal(sha(bytes),sha256);
const {responses,expected,startedAt}=JSON.parse(bytes);
const {artwork,owner,...release}=pin;
const generated=inventory(release);
assert.deepEqual(generated,artwork);
const now=1000*startedAt;
const inputs=JSON.parse(readFileSync(drafts));
assert.deepEqual(inputs.map(x=>x.name),['activation','approval','growth','lp','royalty']);
const controls=[];
function rejects(label,fn){
  assert.throws(fn,Error,label);
  controls.push(label);
}
for(const row of inputs){
  const {request:b,response:d,fees}=row;
  const a=d.provenance, isClaim=b.action==='claim', item=d.claim_operations?.[0];
  const descriptor=item?{address:item.asset,symbol:item.symbol,decimals:item.decimals}:
    {address:b.source_asset,symbol:b.source_asset===ZERO?'ETH':'ZZZ',decimals:18};
  const p={chain:row.chain,owner:b.wallet,assets:[descriptor],lpAssets:[ZERO,row.zzz],
    configuration:a.configuration_sha256??a.deployment_configuration_sha256,
    confirmations:a.confirmations,maxAgeSeconds:120,review:{pool:b.pool_id,fingerprint:d.contribution_policy?.fingerprint,
    lossBps:300,[isClaim?'claim':'entry']:{fees,target:isClaim?row.router:row.entry,
      identity:a.activation_configuration_sha256??a.transaction_configuration_sha256}}};
  const card={id:item?.token_id??b.token_id,status:b.action==='activate'?'dormant':'active',
    activated:b.action!=='activate',royaltiesOpen:true};
  const kind=isClaim?(item.royalty?'royalties':'lp'):'contribute';
  if(item)card.balances={[kind]:[{asset:item.asset,amount:BigInt(item.view_raw)}]};
  const s={block:a.block_number,hash:a.block_hash,timestamp:a.block_timestamp,owner:b.wallet,cards:[card],
    lifecycle:{paused:false,new_economic_work_available_by_lifecycle:true,claims_available_by_lifecycle:true,
               lp_exit_started:false}};
  const units=String(b.amount_in??'0').padStart(19,'0');
  const q=intent(p,s,card,descriptor.address,kind,units.slice(0,-18)+'.'+units.slice(-18));
  assert.deepEqual(q.body,b);
  assert.ok(review(p,s,q,d,4000).title);
  for(const [name,mutate] of [
    ['calldata',x=>x.transaction.data+='00'],['expiry',x=>x.expires_at=4000],
    ['head',x=>x.provenance.block_number++],['gas',x=>x.network_gas.suggested_limit='1'],
    ['value',x=>x.transaction.value='0xff'],['payee',x=>x.transaction.to=ZERO],
    ['economic',x=>{if(item)x.claim_operations[0].simulated_raw='0';
      else if(x.approval_steps.length)x.approval_steps[0].amount_raw='999999999999999999999999';
      else x.contribution.marginal_deployed_usd_18='0';}]]){
    const changed=structuredClone(d);
    mutate(changed);
    rejects(row.name+'-'+name,()=>review(p,s,q,changed,4000));
  }
}
for(const text of ['-1','1e9','0','0.0000001','1,000',' 1','3.'])rejects('input-'+text,()=>amount(text,6));
rejects('escaped duplicate',()=>decode('{"asset":"ETH","\\u0061sset":"ZZZ"}'));
const run=async(change,offset=0)=>{
  const reader=new V12Reader(path=>{
    const row=structuredClone(responses[path]);
    if(change)change(path,row);
    return row;
  },()=>now);
  return reader.load({...pin,artwork:generated},offset);
};
const snap=await run();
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
const first='/v1/nfts/'+snap.ids[0]+'/at/';
for(const [label,mutate] of [
  ['foreign-owner',r=>r.owner=ZERO],['altered-payout',r=>r.previously_claimed.assets[0].total_raw='98'],
  ['fake-exit',r=>r.principal_return.paid=true],['mixed-head',r=>r.provenance.block_hash='0x'+'0'.repeat(64)],
  ['unverified-token',r=>r.claimable.royalties[0].asset_verified=false]]){
  await assert.rejects(run((path,r)=>{if(path.startsWith(first))mutate(r);}),/V12 read refused/);
  controls.push(label);
}
await assert.rejects(run(null,1000),/card page/);
// Separate one-card DOM model. GET rows here are purpose-built UI doubles,
// never an observed deployment. POST responses come from the Python handlers.
function actionModel(rows,active) {
  const d=rows[0].response,a=d.provenance, claim=rows[3].response.provenance;
  const id=d.token_id,info=generated[id],holder=rows[0].request.wallet;
  const conf=a.deployment_configuration_sha256;
  assert.equal(claim.configuration_sha256,conf);
  const review={pool:d.pool_id,fingerprint:d.contribution_policy.fingerprint,lossBps:d.execution_limit_bps,
    entry:{identity:a.activation_configuration_sha256,target:rows[0].entry,fees:rows[0].fees},
    claim:{identity:claim.transaction_configuration_sha256,target:rows[3].router,fees:rows[3].fees}};
  const model={...release,configuration:conf,review};
  const b=a.block_number,t=a.block_timestamp,h=a.block_hash;
  const anchor={...a,configuration_sha256:conf,finality:'confirmation_depth_only',
    deployment_block:claim.deployment_block,deployment_block_hash:claim.deployment_block_hash};
  const life=responses['/v1/protocol'].lifecycle;
  const common={chain_id:pin.chain,lifecycle:life,provenance:anchor};
  const routes={'/v1/protocol':{...responses['/v1/protocol'],...common}};
  const prefix='/v1/wallets/'+holder;
  const ids={token_ids:[id],count:1,inventory_sha256:sha(id),wallet:holder};
  const summary=responses[prefix+'/summary-all/'+b];
  const history={...summary.history,minted_count:info.ordinal};
  const lp=rows[3].response.claim_operations[0],royalty=rows[4].response.claim_operations[0];
  const usd=active?'100000000000000000000':'0';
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
    const key=prefix+'/aggregate/'+b+'/'+offset, orig=responses[key];
    routes[key]={...orig,...common,...ids,history,verified_count:1,
      earnings:{...earnings(orig.earnings),...ids}};
  }
  const item=structuredClone(responses[template+suffix]);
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
  routes[nft+'/earnings'+suffix]={...earnings(responses[template+'/earnings'+suffix]),token_id:id};
  return {routes,model,id,t};
}
function zeroIncome(r){
  for(const k of ['lp_individual','lp_collective','royalties']){
    r[k+'_raw']='0';
    r.usd_at_current_price_18[k]='0';
  }
}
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
  page.setDefaultTimeout(15000);
  await page.addInitScript(t=>{window.labTime=t; Date.now=()=>window.labTime;},now);
  page.on('pageerror',e=>errors.push(e.name));
  let mode='off',gets=0,imagesSeen=0;
  const protocol=responses['/v1/protocol'];
  const paths=Object.keys(responses);
  function alter(row,path){
    const exited=mode==='returns';
    if(exited){
      const life={...protocol.lifecycle,lp_exit_started:true,lp_exit_phase:'ready',lp_exit_phase_code:3,
        new_economic_work_available_by_lifecycle:false};
      row.lifecycle=life;
      if(row.earnings)row.earnings.lifecycle=life;
      if(row.summary)row.summary.lp_usd_18='0';
    }
    if(mode==='stages'&&path.startsWith('/v1/nfts/'+snap.ids[0]+'/earnings/'))
      for(const r of [...row.all_time,...row.last_24h])zeroIncome(r);
    if(!row.position)return;
    const pos=row.position, ret=row.principal_return;
    const i=snap.ids.indexOf(row.token_id);
    const setValue=n=>{
      pos.current_lp_value.raw=n===null?null:String(BigInt(n)*10n**18n);
      pos.current_lp_value.available=pos.evolution_value_available=n!==null;
    };
    if(exited){
      pos.status='exited';
      pos.evolution='lp_exited';
      pos.local_custody.lp_token_id=null;
      delete pos.local_custody.portfolio;
      setValue(0);
      const paid=i===0,zero=i===2;
      Object.assign(ret,{allocated:true,phase:'ready',phase_code:3,paid,
        holder_claim_available_by_lifecycle:!paid&&!zero,automatic_payout_available_by_lifecycle:!paid&&!zero});
      pos.principal_redeemable=!paid&&!zero;
      for(const r of ret.assets){
        r.allocated_raw=zero?'0':'100';
        r.remaining_raw=r.claimable_raw=paid?'0':r.allocated_raw;
      }
    }
    if(mode==='stages'){
      if(i===0){
        Object.assign(pos,{status:'dormant',evolution:'dormant',royalty_weight:0,activated:false,
          shares_raw:'0',local_custody:null});
        setValue(0);
        for(const r of row.previously_claimed.assets)r.lp_raw=r.royalties_raw=r.total_raw='0';
        for(const r of [...row.claimable.lp,...row.claimable.royalties])r.raw='0';
      }
      if(i===1){pos.evolution='activated';setValue(100);}
      if(i===2){pos.evolution='singularity';setValue(15000);}
      if(i===3){pos.status='parked';pos.evolution='activated';pos.local_custody.lp_token_id=null;
        delete pos.local_custody.portfolio;setValue(null);}
    }
  }
  await page.route('**/*',async route=>{
    const request=route.request(), url=new URL(request.url()), path=url.pathname;
    if(request.method()==='GET' && url.origin===base && !url.search){
      if(Object.hasOwn(responses,path)){
        gets++;
        const row=structuredClone(responses[path]);
        alter(row,path);
        if(mode==='bad-owner'&&path.startsWith(first))row.owner=ZERO;
        return route.fulfill({json:row});
      }
      if(path==='/v12/release.js'&&mode!=='off')
        return route.fulfill({contentType:'text/javascript',body:'export const RELEASE='+JSON.stringify(release)});
      if(path.startsWith('/assets/nfts/') && images.has(path.slice(13))){
        imagesSeen++;
        if(mode==='corrupt')return route.fulfill({contentType:'image/svg+xml',body:'<svg/>'});
        return route.fulfill({path:join(site,path)});
      }
      if(Object.hasOwn(sources,path.slice(1)))return route.fulfill({path:join(site,path)});
    }
    unexpected.push(request.method());
    return route.abort();
  });
  await page.goto(base+'/v12/index.html');
  assert.equal(await page.locator('#lookup').isVisible(),false);
  assert.equal(gets,0);
  profiles.push('default-null');
  mode='portfolio';
  await page.reload();
  await page.locator('#owner').fill(owner);
  const articles=page.locator('article');
  const start=performance.now();
  await page.locator('#submit').click();
  await page.waitForFunction(()=>document.querySelectorAll('article img').length===8);
  const ms=Math.ceil(performance.now()-start);
  assert.equal(gets,35);
  assert.equal(imagesSeen,8);
  assert.ok(ms<120000);
  assert.equal(await articles.count(),8);
  assert.ok((await page.locator('.metrics').innerText()).includes('$2,500,000.00'));
  assert.equal(await articles.first().locator('.pill').textContent(),'Enhanced');
  profiles.push('1000-66-eight');
  await page.setViewportSize({width:375,height:815});
  for(const state of ['stages','returns','corrupt']){
    mode=state;
    const prev=imagesSeen;
    await page.locator('#submit').click();
    await page.waitForFunction(()=>document.querySelectorAll('article img').length===8 ||
      [...document.querySelectorAll('.art')].filter(e=>e.textContent.includes('unavailable')).length===8);
    assert.equal(imagesSeen-prev,8);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
    if(mode==='stages'){
      assert.equal(await articles.first().getByText('Reward balances').count(),0);
      assert.equal(await articles.nth(1).locator('.pill').textContent(),'Activated');
      assert.equal(await articles.nth(2).locator('.pill').textContent(),'Singularity');
      assert.match(await articles.nth(3).innerText(),/Valuation unavailable/);
    }else if(mode==='returns'){
      for(const [i,label] of ['Principal paid','Principal payout pending','No principal due'].entries()){
        assert.ok((await articles.nth(i).innerText()).includes(label));
        assert.equal(await articles.nth(i).locator('.pill').textContent(),'LP exited');
        assert.equal(await articles.nth(i).getByText('Reward balances').count(),1);
      }
    }else assert.equal(await page.locator('.art img').count(),0);
    profiles.push(state);
  }
  mode='bad-owner';
  await page.locator('#submit').click();
  await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('unavailable'));
  assert.equal(await articles.count(),0);
  await page.locator('#owner').fill(ZERO);
  await page.locator('#submit').click();
  assert.match(await page.locator('#status').innerText(),/nonzero/);
  assert.equal(await page.locator('#view').innerText(),'');
  profiles.push('invalidated');
  const forms=[];
  for(const active of [false,true]){
    mode='form';
    const model=actionModel(inputs,active);
    const cardInfo=generated[model.id];
    images.add(imageName({...cardInfo,stage:active?'activated':'dormant'}));
    await page.route(base+'/v12/release.js',route=>route.fulfill({contentType:'text/javascript',
      body:'export const RELEASE='+JSON.stringify(model.model)}),{times:1});
    await page.route(base+'/v1/**',async route=>{
      const req=route.request(), path=new URL(req.url()).pathname;
      if(req.method()==='GET' && Object.hasOwn(model.routes,path))return route.fulfill({json:model.routes[path]});
      if(req.method()==='POST' && ['/v1/transactions/prepare','/v1/activation/prepare'].includes(path)){
        const row=inputs.find(r=>isDeepStrictEqual(r.request,req.postDataJSON()));
        if(row && path===(row.request.action==='claim'?'/v1/transactions/prepare':'/v1/activation/prepare')){
          forms.push(row.name);
          return route.fulfill({json:row.response});
        }
      }
      unexpected.push(req.method());
      return route.abort();
    });
    await page.reload();
    await page.evaluate(t=>{window.labTime=t*1000;},model.t);
    await page.locator('#owner').fill(owner);
    await page.locator('#submit').click();
    await page.waitForFunction(()=>document.querySelector('article img')||document.querySelector('#status').textContent.includes('unavailable'));
    assert.equal(await articles.count(),1);
    const action=articles.locator('form').last();
    for(const index of (active?[2]:[0,1])){
      await action.locator('select').selectOption({index:index===0?0:1});
      await action.locator('input').fill(index===2?'5':'100');
      await action.locator('button').click();
      await page.waitForFunction(()=>document.querySelector('.preview').textContent.includes('Nothing sent'));
      assert.match(await articles.locator('.preview').innerText(),[/Activate NFT/,/Approval only/,/Grow attached LP/][index]);
      assert.equal(await articles.locator('.pill').textContent(),active?'Activated':'Dormant');
    }
    if(active){
      const claims=articles.locator('form').first();
      for(const index of [0,1]){
        await claims.locator('select').selectOption({index});
        await claims.locator('button').click();
        await page.waitForFunction(()=>document.querySelector('.preview').textContent.includes('Nothing sent'));
        assert.match(await articles.locator('.preview').innerText(),index===0?/LP reward claim/:/Royalty claim/);
      }
    }
    await page.evaluate(()=>{window.labTime+=120000;document.dispatchEvent(new Event('visibilitychange'));});
    assert.equal(await articles.count(),0);
    await page.unroute(base+'/v1/**');
  }
  assert.deepEqual(forms,['activation','approval','growth','lp','royalty']);
  assert.deepEqual(errors,[]);
  assert.deepEqual(unexpected,[]);
  const report={schema:1,fixture_sha256:sha256,pins_sha256:sha(manifest),website_sha256:sources,
    browser:browser.version(),profiles,modelled_browser_forms:forms,synthetic_current_preparers:inputs.map(x=>x.name),
    refusals:controls,verified_ids:1000,descriptors:66,cards:8,view_gets:35,window_seconds:86400,
    mocked_transport_ms:ms,approved:false,connected_provider:false,public_requests:0,submitted:0};
  writeFileSync(out,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  console.log(profiles.join(', '),ms+' ms fixture',controls.length+' refusals');
} catch(error) {
  console.error(error.name,error.stack.split('\n').filter(l=>l.includes('check.mjs')).slice(-3),errors,unexpected);
  process.exitCode=1;
} finally { await browser.close(); }
