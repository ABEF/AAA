// Real V12 planner envelopes with controlled API and browser states. No service adoption.
import {createRequire} from 'node:module';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import assert from 'node:assert/strict';
const [site,original,planFile,out]=process.argv.slice(2);
const sha=data=>createHash('sha256').update(data).digest('hex');
const mod=name=>import(pathToFileURL(resolve(site,'v12',name+'.js')));
const {selection,checkPlan,estimate}=await mod('claims');
const {V12Reader,ZERO}=await mod('reader');
const {inventory,imageName,ARTWORK_CID}=await mod('art');
const {chromium}=createRequire(import.meta.url)('playwright');
const source=readFileSync(join(original,'private.json')), manifest=readFileSync(join(original,'pins.json'));
assert.equal(sha(manifest),'ee1108b6281244c9e07b2a6c5feca02889531353b2ea313ed709d48ae42ce508');
const {pin,sha256}=JSON.parse(manifest);
assert.equal(sha(source),sha256);
const {responses,expected}=JSON.parse(source);
const {artwork,owner,...release}=pin;
assert.deepEqual(inventory(release),artwork);
const raw=readFileSync(planFile),plans=JSON.parse(raw);
assert.equal(plans.owner,owner);
const {rows}=plans, base=rows.all.response.provenance;
const clock=()=>4002;
const protocol=responses['/v1/protocol'];
const active={...release,artworkCid:ARTWORK_CID,configuration:base.configuration_sha256,review:{
  claim:{fees:plans.fees,identity:base.transaction_configuration_sha256,target:plans.target}
}};
const p={...active,owner,artwork};
const earlier='0x'+sha('wallet planning 98');
function fixture(label,moving=true){
  const operations=rows[label].response.entries;
  const ids=[...new Set(operations.map(r=>r.token_id))];
  const b=moving?98:99,h=moving?earlier:base.block_hash,t=moving?3998:4000;
  const a={...protocol.provenance,configuration_sha256:p.configuration,block_number:b,block_hash:h,block_timestamp:t};
  const common={chain_id:p.chain,lifecycle:protocol.lifecycle,provenance:a};
  const prefix='/v1/wallets/'+owner;
  const start=responses[prefix+'/summary-all/99'];
  const history={...start.history,minted_count:20,through_block:b,block_hash:h};
  const count=ids.length;
  const identity={token_ids:ids,count,inventory_sha256:sha(ids.join(',')),wallet:owner,verified_count:count};
  const native=operations.reduce((n,row)=>n+(row.asset===ZERO?BigInt(row.view_raw):0n),0n);
  const routes={'/v1/protocol':{...protocol,...common}};
  routes[prefix+'/summary-all/'+b]={...start,...common,...identity,history,
    summary:{lp_usd_18:String(BigInt(count)*100n*10n**18n),claimable_eth_wei:String(native)}};
  for(let i=0;i<66;i+=4){
    routes[prefix+'/aggregate/'+b+'/'+i]={...responses[prefix+'/aggregate/99/'+i],...common,...identity,
      history,verified_count:0,complete:false,earnings:null,earnings_error:'earnings_unavailable'};
  }
  const suffix='/at/99/'+base.block_hash;
  const old='/at/'+b+'/'+h;
  const template='/v1/nfts/'+expected.ids[0];
  for(const id of ids){
    const c=structuredClone(responses[template+suffix]);
    const {traits,ordinal}=artwork[id];
    Object.assign(c,common,{token_id:id,mint_ordinal:ordinal,traits});
    Object.assign(c.position,{royalty_weight:['Commun','Rare','Legendary'].indexOf(traits.rarity)+1,evolution:'activated'});
    c.position.current_lp_value.raw=String(100n*10n**18n);
    c.previously_claimed={available:false};
    Object.assign(c.royalty_reporting.opening,{mint_end:300,claims_open_at:3900,claims_open:true});
    for(const [key,flag] of [['lp',false],['royalties',true]]){
      for(const row of c.claimable[key]){
        const op=operations.find(r=>r.asset===row.asset && r.royalty===flag && r.token_id===id);
        row.raw=op?.view_raw??'0';
      }
    }
    const path='/v1/nfts/'+id;
    routes[path+old]=c;
    const fresh=structuredClone(c);
    Object.assign(fresh.provenance,{block_number:99,block_hash:base.block_hash,block_timestamp:4000});
    routes[path+suffix]=fresh;
    const income=structuredClone(responses[template+'/earnings'+suffix]);
    income.provenance={...a,epochs:[{controller:p.access,activation_cutoff:null,history}]};
    income.token_id=id;
    income.window={after_timestamp_exclusive:t-86400,through_timestamp_inclusive:t};
    for(const period of [income.last_24h,income.all_time]){
      for(const r of period){
        const units=key=>c.claimable[key].find(x=>x.asset===r.asset)?.raw??'0';
        r.lp_individual_raw=units('lp');
        r.lp_collective_raw='0';
        r.royalties_raw=units('royalties');
        for(const k of ['lp_individual','lp_collective','royalties'])
          r.usd_at_current_price_18[k]=r[k+'_raw']==='0'?'0':null;
      }
    }
    routes[path+'/earnings'+old]=income;
  }
  return {routes,ids,suffix,old};
}

const controls=[],checked=[];
async function context(label,moving=true){
  const model=fixture(label,moving);
  const reads=[];
  const read=async path=>{
    reads.push(path);
    assert.ok(Object.hasOwn(model.routes,path));
    return structuredClone(model.routes[path]);
  };
  const s=await new V12Reader(read,()=>4002000).load(p);
  assert.equal(s.earned,null);
  const controller=new AbortController();
  const group=await selection(p,s,read,controller.signal,undefined,{unpriced:true});
  assert.deepEqual(group.body,rows[label].request);
  assert.equal(group.next,null);
  reads.length=0;
  const plan=structuredClone(rows[label].response);
  const verify=()=>checkPlan(p,s,group,plan,read,controller.signal,clock);
  return {...model,s,plan,group,read,reads,controller,verify};
}
for(const [label,moving,n] of [['all',true,32],['high',true,2],['mixed',true,2],['frozen16',true,16],
  ['firstBlocked',true,1],['unavailable',true,0],['page',false,4]]){
  const ctx=await context(label,moving);
  const view=await ctx.verify();
  assert.equal(view.accepted.length,n);
  assert.equal(view.deferred.length,ctx.group.items.length-n);
  assert.equal(ctx.reads.length,moving?2*new Set(view.accepted.map(x=>x.claim.token_id)).size:0);
  assert.equal(view.until,4060);
  checked.push({label,entries:ctx.group.items.length,payable:n,proof_gets:ctx.reads.length});
}
const cases={
  target:d=>d.transaction.to=ZERO,
  data:d=>d.transaction.data+='00',
  fee:d=>d.network_gas.suggested_limit='1',
  activation:d=>d.action='activate',
  origin:d=>d.provenance.deployment_block=0,
  wrongLedger:d=>d.claim_operations[1].royalty=false,
  precision:d=>d.claim_operations[1].decimals=18,
  simulated:d=>d.claim_operations[1].simulated_raw='1',
  extra:d=>d.claim_operations.push(d.claim_operations[0]),
  zeroValue:d=>d.transaction.value='0x1',
  wrongPlan:(_,x)=>x.plan.wallet=ZERO,
  rollout:(_,x)=>x.plan.automatic_submission=true,
  hidden:(_,x)=>x.plan.entries.pop(),
  duplicate:(_,x)=>x.plan.entries[0]=x.plan.entries[1],
  changed:(_,x)=>x.plan.entries[1].view_raw='1',
  remainder:(_,x)=>x.plan.remaining_claims.push({}),
  expired:(_,x)=>x.plan.expires_at=4001,
  trials:(_,x)=>x.plan.planning.trial_count=11,
  reorg:(_,x)=>x.plan.provenance.block_hash=earlier,
  transferred:(_,x)=>x.routes['/v1/nfts/'+x.ids[1]+x.suffix].owner=ZERO,
  paid:(_,x)=>x.routes['/v1/nfts/'+x.ids[1]+x.suffix].claimable.lp[0].raw='0',
  abort:(_,x)=>x.controller.abort()
};
for(const [label,mutate] of Object.entries(cases)){
  const x=await context('page');
  mutate(x.plan.next_batch,x);
  await assert.rejects(x.verify);
  controls.push(label);
}
console.log('Planner reviews',checked.length,'negative controls',controls.length);
// Check selection boundaries without asking the planner for unauthorized bulk work.
{
  const c=await context('page');
  c.s.quotes=new Map(p.assets.map(a=>[a.address,10n**36n]));
  const first=c.s.cards[0];
  const balances=[...first.balances.lp,...first.balances.royalties];
  assert.equal(balances.length,67);
  for(const entry of balances)entry.amount=1n;
  balances[0].amount=null;
  c.s.cards[1].activated=false;
  const seen=new Set(),sizes=[];
  let cursor;
  do{
    const part=await selection(p,c.s,c.read,c.controller.signal,cursor);
    for(const entry of part.body.claims)seen.add(JSON.stringify(entry));
    assert.equal(part.unknown.length,sizes.length?0:1);
    sizes.push(part.items.length);
    cursor=part.next;
  }while(cursor);
  assert.deepEqual(sizes,[32,32,2]);
  assert.equal(seen.size,66);
  const firstGroup=await selection(p,c.s,c.read,c.controller.signal);
  balances[0].amount=0n;
  first.balances.royalties.reverse();
  const resumed=await selection(p,c.s,c.read,c.controller.signal,firstGroup.next);
  const final=await selection(p,c.s,c.read,c.controller.signal,resumed.next);
  const merged=[firstGroup,resumed,final].flatMap(g=>g.body.claims.map(x=>JSON.stringify(x)));
  assert.deepEqual(merged,[...seen]);
  controls.push('unknown became zero and rows reversed between groups');
  first.royaltiesOpen=false;
  assert.equal((await selection(p,c.s,c.read,c.controller.signal)).items.length,1);
  controls.push('32/32/2 independent entries','unreadable balance','dormant and locked');
}
// Dust is a wallet preference. Do not mix units, inherit prior views or
// convert missing quotes to zero. Test the final micro-unit explicitly.
{
  const c=await context('page'), {s,controller}=c, signal=controller.signal;
  const dollar=10n**18n, token=p.assets.find(a=>a.decimals===6&&a.address===rows.page.request.claims[1].asset);
  const a=token.address, prices=new Map([[a,dollar],[ZERO,dollar]]);
  s.quotes=prices;
  const [first,second]=s.cards;
  const firstSix=first.balances.royalties.find(r=>r.asset===a);
  const secondSix=second.balances.royalties.find(r=>r.asset===a);
  firstSix.amount=499999n;
  secondSix.amount=500000n;
  const run=options=>selection(p,s,c.read,signal,undefined,options);
  let group=await run();
  assert.equal(group.items.length,2);
  assert.equal(group.retained[0].reason,'small');
  assert.equal(group.retained[0].value,999999n);
  assert.equal((await run({small:true})).items.length,4);
  firstSix.amount++;
  group=await run();
  assert.equal(group.items.length,4);
  const paid=estimate(s,group.items,10n);
  assert.equal(paid.net,3n*dollar+13n-10n);
  assert.equal(paid.totals.get(token),1000000n);
  assert(estimate(s,group.items,4n*dollar).net<0n);
  prices.set(a,null);
  assert.equal((await run({small:true})).retained[0].reason,'unpriced');
  assert.equal((await run({unpriced:true})).items.length,4);
  assert.equal(estimate(s,group.items,10n).net,null);
  prices.set(a,dollar);
  firstSix.amount=null;
  group=await run();
  assert.equal(group.retained[0].reason,'incomplete');
  assert.equal(group.unknown.length,1);
  firstSix.amount=0n;
  secondSix.amount=0n;
  for(const card of s.cards){
    card.balances.lp.find(r=>r.asset===ZERO).amount=dollar/4n;
    card.balances.royalties.find(r=>r.asset===ZERO).amount=dollar/4n;
  }
  group=await run();
  assert.equal(group.items.length,4);
  assert.equal(estimate(s,group.items,0n).gross,dollar);
  second.balances.royalties.find(r=>r.asset===ZERO).amount--;
  assert.equal((await run()).items.length,0);
  assert.equal((await run({small:true})).items.length,4);
  controls.push('6 decimals at 999999 and 1000000','18 decimals across both books',
    'unreadable vs unpriced','net vs fee ceiling');
}
// Twenty wallet-wide $0.05 entries cross the threshold only on the last card.
{
  const c=await context('all',false), {s,controller}=c, signal=controller.signal;
  const total=10n**18n;
  s.quotes=new Map([[ZERO,total]]);
  const setAmount=card=>{
    card.balances.lp.find(x=>x.asset===ZERO).amount=total/20n;
    for(const entry of card.balances.royalties)entry.amount=0n;
  };
  s.cards.forEach(setAmount);
  const more=expected.ids.filter(id=>!s.ids.includes(id)).slice(0,4);
  s.ids=[...s.ids,...more];
  s.mintedCount=1000;
  let reads=0;
  const read=async path=>{
    reads++;
    const id=path.split('/')[3],{traits,ordinal}=artwork[id];
    const copy=structuredClone(c.routes['/v1/nfts/'+s.ids[0]+c.old]);
    Object.assign(copy,{token_id:id,mint_ordinal:ordinal,traits});
    copy.position.royalty_weight=['Commun','Rare','Legendary'].indexOf(traits.rarity)+1;
    for(const x of copy.claimable.lp)x.raw=x.asset===ZERO?String(total/20n):'0';
    for(const x of copy.claimable.royalties)x.raw='0';
    return copy;
  };
  const partial=await selection(p,s,read,signal);
  assert.equal(reads,8);
  assert.equal(partial.items.length,0);
  assert.equal(partial.retained[0].reason,'incomplete');
  await assert.rejects(selection(p,{...s},read,signal,partial.next));
  await assert.rejects(selection(p,s,read,signal,partial.next,{small:true}));
  const full=await selection(p,s,read,signal,partial.next);
  assert.equal(reads,12);
  assert.equal(full.next,null);
  assert.equal(full.items.length,20);
  assert.equal(new Set(full.items.map(x=>x.claim.token_id)).size,20);
  controls.push('twenty five-cent rewards across pages','stale wallet and option cursors');
}
const modules=['app.js','portfolio.css','reader.js','index.html','release.js','catalog.js','prepare.js','art.js',
  'transport.js','claims.js','keccak.js'].map(x=>'v12/'+x);
const hashes=Object.fromEntries(modules.map(x=>[x,sha(readFileSync(join(site,x)))]));
const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,
  args:['--disable-background-networking']});
const baseURL='http://127.0.0.1:48973', events=[], errors=[];
try{
  const page=await browser.newPage({serviceWorkers:'block'});
  page.setDefaultTimeout(7500);
  await page.addInitScript(()=>{Date.now=()=>4002000;});
  page.on('pageerror',e=>errors.push(e.name));
  let model,label,posts=0,broken=false,off=true,hold,gate;
  await page.route('**/*',async r=>{
    const req=r.request(),url=new URL(req.url()),path=url.pathname;
    if(url.origin===baseURL && !url.search){
      if(req.method()==='POST' && path==='/v1/claims/plan' && !off &&
          isDeepStrictEqual(req.postDataJSON(),rows[label].request)){
        posts++;
        if(hold){hold();await gate;}
        return r.fulfill({json:rows[label].response});
      }
      if(req.method()==='GET'){
        if(!off && path==='/v12/release.js')
          return r.fulfill({contentType:'text/javascript',body:'export const RELEASE='+JSON.stringify(active)});
        if(Object.hasOwn(hashes,path.slice(1)))return r.fulfill({path:join(site,path)});
        if(!off && Object.hasOwn(model.routes,path))return r.fulfill({json:model.routes[path]});
        if(!off && (path.startsWith('/assets/nfts/')||path.startsWith('/ipfs/'+ARTWORK_CID+'/'))){
          const name=path.split('/').at(-1);
          if(model.ids.some(id=>imageName({...artwork[id],stage:'activated'})===name)){
            if(broken)return r.fulfill({status:503,body:''});
            return r.fulfill({path:join(site,'assets/nfts',name),contentType:'image/svg+xml'});
          }
        }
      }
    }
    errors.push(req.method()+' '+path.slice(0,20));
    return r.abort();
  });
  const url=baseURL+'/v12/index.html';
  await page.goto(url);
  assert.equal(await page.locator('#lookup').isVisible(),false);
  off=false;
  for(label of ['page','mixed','high','firstBlocked','unavailable','all']){
    broken=label==='page';
    model=fixture(label);
    if(label==='page'){
      // Under one dollar in each asset. The default must keep the original
      // units and issue no planner request until the user opts in.
      for(const [path,item] of Object.entries(model.routes)){
        if(!path.includes('/earnings/'))continue;
        for(const row of [...item.last_24h,...item.all_time]){
          const price=10n**16n;
          row.current_price={available:true,usd_per_token_18:String(price)};
          for(const k of ['lp_individual','lp_collective','royalties'])
            row.usd_at_current_price_18[k]=String(BigInt(row[k+'_raw'])*price/10n**BigInt(row.decimals));
        }
      }
    }
    await page.setViewportSize({width:label==='all'?390:1280,height:840});
    await page.goto(url);
    await page.locator('#owner').fill(owner);
    await page.locator('#submit').click();
    const launch=page.getByRole('button',{name:'Preview claim all'});
    await launch.waitFor();
    if(broken){
      const card=page.locator('article').first();
      const retry=card.getByRole('button',{name:'Retry image'});
      await retry.waitFor();
      broken=false;
      await retry.click();
      await card.locator('img').waitFor();
      assert.equal(posts,0);
      events.push('independent image retry');
    }
    const before=posts;
    // The capture deliberately has no USD prices. A missing quote is
    // different from a zero amount and must not silently prepare a claim.
    await launch.click();
    await page.getByText('Balances kept for later',{exact:true}).waitFor();
    assert.equal(posts,before);
    if(label==='page'){
      assert.ok((await page.locator('.claims').textContent()).includes('Under $1'));
      await page.getByLabel('Include balances under $1').check();
    }else{
      await page.getByLabel('Include tokens without a USD price').check();
    }
    await launch.click();
    const box=page.locator('.claims .preview');
    await box.waitFor();
    assert.equal(posts,before+1);
    const text=await box.textContent();
    const n=rows[label].response.next_batch?.claim_operations.length??0;
    assert.ok(text.includes(n+' of '+rows[label].request.claims.length+' selected entries ready.'));
    assert.ok(text.includes('Nothing sent'));
    assert.equal(text.includes('Claim router'),n!==0);
    if(label==='page'){
      assert.ok(text.includes('After gas budget'));
      events.push('priced dust excluded then restored');
      assert.ok(text.includes('2.000000000000000013') && text.includes('50.000013'));
    }
    if(label==='all'){
      await box.locator('summary').first().click();
      assert.equal(await box.locator('details .row').count(),32);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    if(label==='high'){
      await page.getByLabel('Include balances under $1').check();
      assert.equal(await box.count(),0);
    }
    events.push(label);
  }
  let releaseHold;
  gate=new Promise(resolve=>{releaseHold=resolve;});
  const waiting=new Promise(resolve=>{hold=resolve;});
  await page.getByRole('button',{name:'Preview claim all'}).click();
  await waiting;
  await page.locator('#owner').fill(ZERO);
  releaseHold();
  await page.waitForLoadState('networkidle');
  assert.equal(await page.locator('#view').textContent(),'');
  assert.equal(posts,7);
  assert.deepEqual(errors,[]);
  events.push('change account while waiting');
  const summary={website:hashes,plans_sha256:sha(raw),fixture_sha256:sha(source),checked,controls,events,
    browser:browser.version(),signed:false,submitted:0,approved:false,
    scope:'V12 planner with injected balances, refusal and gas conditions. Modelled ownership GETs and intercepted Chrome requests.'};
  writeFileSync(out,JSON.stringify(summary,null,2)+'\n',{flag:'wx'});
  console.log('Chrome passed',events);
}finally{await browser.close();}
