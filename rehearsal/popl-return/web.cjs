// Two competing canonical suffixes, original local responses only. No live service or wallet.
const {chromium}=require('playwright');
const {readFileSync,writeFileSync}=require('node:fs');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');

function exact(raw,d){
  const n=String(raw).padStart(d+1,'0');
  return (n.slice(0,-d).replace(/\B(?=(\d{3})+(?!\d))/g,',')+'.'+n.slice(-d)).replace(/0+$/,'').replace(/\.$/,'');
}

function verify({items,paths,owner,pins,stamp},a) {
  const aggregate=paths['/v1/wallets/'+owner+'/aggregate/55/0'];
  assert.equal(aggregate.complete,true);
  assert.equal(aggregate.history.checkpoint.sha256,pins.checkpoint);
  assert.equal(aggregate.history.checkpoint.block_number,25);
  assert.deepEqual(items.map(c=>c.mint_ordinal).sort(),[1,2,3,4,a?5:6]);
  const histories=items.map(c=>{
    const e=paths['/v1/nfts/'+c.token_id+'/earnings/at/55/'+aggregate.history.block_hash];
    assert(e.available && !e.claims_and_conversions_are_income);
    assert.equal(e.window.after_timestamp_exclusive,stamp-86400);
    assert.equal(e.window.through_timestamp_inclusive,stamp);
    assert.equal(e.owner,owner);
    for(const row of e.all_time) {
      const paid=c.previously_claimed.assets.find(r=>r.asset===row.asset);
      const due=k=>BigInt(c.claimable[k].find(r=>r.asset===row.asset)?.raw||0);
      assert.equal(BigInt(row.lp_individual_raw)+BigInt(row.lp_collective_raw),due('lp')+BigInt(paid.lp_raw));
      assert.equal(BigInt(row.royalties_raw),due('royalties')+BigInt(paid.royalties_raw));
      if(c.mint_ordinal===1 && row.asset===pins.lpAssets[0])
        assert.equal(BigInt(paid.lp_raw),a?8273405957n:0n);
      if(c.mint_ordinal===3 && row.asset===pins.royaltyAssets[1])
        assert.equal(BigInt(paid.royalties_raw),a?0n:33480n);
    }
    return e;
  });
  for(const period of ['all_time','last_24h']){
    assert.equal(aggregate.earnings[period].length,3);
    for(const row of aggregate.earnings[period])
      for(const field of ['lp_individual_raw','lp_collective_raw','royalties_raw'])
        assert.equal(BigInt(row[field]),histories.reduce((s,e)=>s+BigInt(e[period].find(r=>r.asset===row.asset)[field]),0n));
  }
}

async function displayed(page,view){
  await page.waitForFunction(()=>document.querySelectorAll('article').length===5||
      /unavailable|expired/i.test(document.querySelector('#status').textContent),undefined,{polling:100,timeout:120000});
  const rendered=await page.locator('article').evaluateAll(nodes=>nodes.map(node=>({
    title:node.querySelector('h2').textContent,text:node.textContent,
    rows:Array.from(node.querySelectorAll('.row'),row=>Array.from(row.children,e=>e.textContent))
  })));
  assert.equal(rendered.length,5,'Rejected consistent portfolio');
  for(const [i,c] of view.items.entries()){
    const item=rendered[i];
    assert.equal(item.title,'PoPL #'+c.mint_ordinal);
    if(!c.position.activated){assert(item.text.includes('Dormant'));continue;}
    assert(item.text.includes(c.principal_return.paid?'Principal paid':'Principal payout pending'));
    for(const [key,name] of [['lp','LP'],['royalties','Royalty']])
      for(const row of c.claimable[key]){
        const matches=item.rows.filter(([k])=>k===name+' · '+row.symbol).map(r=>r[1]);
        assert.deepEqual(matches,BigInt(row.raw)?[exact(row.raw,row.decimals)]:[]);
      }
  }
}

async function run(bundle,base,output){
  const [a,b]=['a','b'].map(label=>JSON.parse(readFileSync(join(base,'private-'+label+'.json'))));
  assert.deepEqual(a.pins,b.pins);
  assert.equal(a.owner,b.owner);
  assert.equal(a.stamp,b.stamp);
  assert.notEqual(a.paths['/v1/protocol'].provenance.block_hash,b.paths['/v1/protocol'].provenance.block_hash);
  verify(a,true);verify(b,false);
  const hashes=JSON.parse(readFileSync(join(bundle,'release','popl.json'))).website_sha256;
  const origin='http://127.0.0.1:18786';
  const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,
    args:['--disable-background-networking','--disable-extensions']});
  let mode='a',release,held,holdNext=false,faults=0,api=0;
  const errors=[];
  try {
    const context=await browser.newContext({serviceWorkers:'block'});
    await context.addInitScript(stamp=>{Date.now=()=>stamp+Math.floor(performance.now());},a.stamp*1000);
    await context.route('**/*',async route=>{
      const req=route.request(),u=new URL(req.url()),name=u.pathname.slice(1);
      if(req.method()==='GET' && u.origin===origin && !u.search){
        if(name==='release.js')return route.fulfill({contentType:'text/javascript',body:'export const RELEASE='+JSON.stringify(a.pins)+';'});
        if(Object.hasOwn(hashes,name)){
          const data=readFileSync(join(bundle,'web','v12',name));
          assert.equal(createHash('sha256').update(data).digest('hex'),hashes[name]);
          return route.fulfill({contentType:name.endsWith('.html')?'text/html':name.endsWith('.css')?'text/css':'text/javascript',body:data});
        }
        if(name==='favicon.ico')return route.fulfill({status:404});
        if(/^assets\/nfts\/[a-zA-Z0-9_-]+\.svg$/.test(name))
          return route.fulfill({body:readFileSync(join(bundle,'web',name)),contentType:'image/svg+xml'});
        if(name.startsWith('v1/')){
          api++;
          if(holdNext && name==='v1/protocol'){
            holdNext=false;
            await new Promise(resolve=>{release=resolve;held();});
            return route.fulfill({json:a.paths[u.pathname]});
          }
          if(mode==='down' && name.includes('/aggregate/')){
            faults++;return route.fulfill({status:503,body:'Unavailable'});
          }
          if(mode==='mixed' && name.includes('/summary-all/')){
            faults++;return route.fulfill({json:a.paths[u.pathname]});
          }
          const src=mode==='a'?a:b;
          if(Object.hasOwn(src.paths,u.pathname))return route.fulfill({json:src.paths[u.pathname]});
        }
      }
      errors.push('unexpected request');await route.abort();
    });
    const pages=await Promise.all([context.newPage(),context.newPage()]);
    for(const page of pages){
      page.setDefaultTimeout(15000);
      page.on('pageerror',err=>errors.push(err.message));
      await page.goto(origin+'/index.html');
      await page.fill('#owner',a.owner);
    }
    const [x,y]=pages;
    const refresh=page=>page.click('#submit');
    const race=process.argv.includes('--race-only');
    if(!race){
    await refresh(x);await displayed(x,a);
    for(mode of ['mixed','down']){
      await refresh(x);
      await x.waitForFunction(()=>document.querySelector('#status').textContent.includes('portfolio unavailable'));
      assert.equal(await x.locator('#view').innerText(),'');
      assert(await x.isEnabled('#submit'));
    }
    assert.equal(faults,2);
    console.log('Both inconsistent and unavailable refreshes cleared the previous portfolio');
    }
    mode='b';
    holdNext=true;
    const stalled=new Promise(resolve=>{held=resolve;});
    await refresh(x);
    await Promise.race([stalled,require('node:timers/promises').setTimeout(6000,null,{ref:false}).then(()=>{throw Error('Missing read');})]);
    const baseline=api;
    await refresh(y);
    await y.waitForFunction(()=>document.querySelector('#status').textContent.includes('Waiting for'));
    assert.equal(api,baseline,'Concurrent request bypassed lock');
    await x.click('#clear');
    release();
    await displayed(y,b);
    assert.equal(await x.locator('#view').innerText(),'');
    await x.fill('#owner',a.owner);
    await Promise.all(pages.map(refresh));
    console.log('Verifying concurrent refreshes',api);
    await Promise.all(pages.map(async page=>{
      try{await displayed(page,b);}
      catch(error){console.log('Final view',api,await page.locator('#status').innerText());throw error;}
    }));
    assert.deepEqual(errors,[]);
    const result={verified:true,raceOnly:race,api,failedRefreshes:faults,concurrentTabs:2,cardsPerWallet:5,block:55};
    writeFileSync(output,JSON.stringify(result),{flag:'wx'});
    console.log(result);
  } finally {release?.();await browser.close();}
}
run(...process.argv.slice(2)).catch(err=>{console.error(err.message.slice(0,240),err.stack.split('\n').slice(-4));process.exitCode=1;});
