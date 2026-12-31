// Two independent Chrome contexts sharing one HTTPS origin and one ingress client IP.
// No request interception, custom clock, extension, connected wallet or POST retries.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {setTimeout:sleep}=require('node:timers/promises');
const {pin,emit,lookup,watch,choose,verify,units,state,setAction,status}=require('./driver.cjs');

let phase='inputs',action,secondaryPhase='init';
const posts=[],reads=[];
let retries=0,secondaryGets=0,secondaryReads=0,badRequest=false;

async function open(browser,origin,secondary){
  const context=await browser.newContext({serviceWorkers:'block',acceptDownloads:false});
  const page=await context.newPage();
  page.setDefaultTimeout(7500);
  const responses=watch(page,origin);
  page.on('request',req=>{
    if(!new URL(req.url()).pathname.startsWith('/v1/'))return;
    if(secondary){
      if(req.method()!=='GET')badRequest=true;
      secondaryGets++;
    }
  });
  page.on('response',resp=>{
    if(!new URL(resp.url()).pathname.startsWith('/v1/'))return;
    const req=resp.request();
    if(resp.status()===429){
      retries++;
      if(req.method()!=='GET'||resp.headers()['retry-after']!=='10')badRequest=true;
    }else if(resp.status()===200){
      if(secondary)reads.push(req);
      else if(req.method()==='POST')posts.push(req);
    }
  });
  await page.goto(origin+'/v12/index.html',{timeout:25000});
  assert.ok(await page.evaluate(()=>window.isSecureContext && !window.ethereum && !!navigator.locks));
  return {page,responses};
}

async function clear(page){
  await page.locator('#clear').click();
  assert.equal(await page.locator('#view').textContent(),'');
  assert.equal(await page.locator('#owner').inputValue(),'');
  assert.ok(await page.locator('#submit').isEnabled());
}

async function cancelRead({page},owner){
  secondaryPhase='cancel';
  await page.locator('#owner').fill(owner);
  const [first]=await Promise.all([
    page.waitForResponse(r=>new URL(r.url()).pathname==='/v1/protocol'),
    page.locator('#submit').click()
  ]);
  assert.equal(first.status(),200);
  assert.equal(await first.finished(),null);
  // Cancel the read while the app is pacing the next GET. The completed protocol
  // response is real. Aborting a live network socket is a separate scenario.
  assert.ok(await page.locator('#submit').isDisabled());
  await clear(page);
  await sleep(1300);
  assert.equal(secondaryGets,1);
  assert.equal(await page.locator('#view').textContent(),'');
  assert.equal(await page.locator('#status').textContent(),'');
  secondaryPhase='cancelled';
}

async function readOther({page,responses},spec,primary){
  secondaryPhase='read';
  const at=responses.length;
  const start=performance.now();
  // The field already has focus so submission can coincide with a primary POST.
  await page.keyboard.press('Enter');
  await page.waitForFunction(()=>!document.querySelector('#submit').disabled,null,{timeout:60000});
  const received=responses.slice(at);
  assert.equal(received.length,4);
  const [protocol,total,aggregate,card]=await Promise.all(received.map(x=>x.resp.json()));
  for(const item of [protocol,total,aggregate,card]){
    assert.equal(item.provenance.block_hash,primary.summary.provenance.block_hash);
    assert.equal(item.provenance.block_number,spec.expected.block);
    assert.equal(item.provenance.block_timestamp,primary.summary.provenance.block_timestamp);
  }
  assert.equal(total.wallet,spec.secondary);
  assert.equal(total.verified_count,1);
  assert.equal(total.summary.lp_usd_18,String(300n*10n**18n));
  assert.equal(total.summary.claimable_eth_wei,'49');
  assert.equal(card.owner,spec.secondary);
  assert.equal(card.mint_ordinal,1);
  assert.equal(card.position.activated,true);
  assert.deepEqual(total.token_ids,[card.token_id]);
  assert.ok(!primary.summary.token_ids.includes(card.token_id));
  for(const [kind,amount] of [['lp','35'],['royalties','14']]){
    assert.deepEqual(card.claimable[kind].map(r=>r.available&&r.asset_verified&&r.raw),[amount,amount]);
  }
  assert.equal(aggregate.wallet,spec.secondary);
  assert.deepEqual(aggregate.token_ids,total.token_ids);
  for(const earnings of [aggregate.earnings,card.card_earnings]){
    const w=earnings.window;
    assert.equal(w.through_timestamp_inclusive,card.provenance.block_timestamp);
    assert.equal(w.through_timestamp_inclusive-w.after_timestamp_exclusive,86400);
    for(const [rows,individual,collective,royalty] of [
      [earnings.all_time,'30','5','14'],[earnings.last_24h,'14','3','6']
    ]){
      const byAsset=new Map(rows.map(r=>[r.asset,[r.lp_individual_raw,r.lp_collective_raw,r.royalties_raw]]));
      assert.equal(rows.length,3);
      assert.deepEqual(byAsset.get(card.claimable.lp[0].asset),[individual,collective,royalty]);
      assert.deepEqual(byAsset.get(card.claimable.lp[1].asset),[individual,collective,'0']);
      assert.deepEqual(byAsset.get(card.claimable.royalties[1].asset),['0','0',royalty]);
    }
  }
  await page.waitForFunction(()=>document.querySelector('.grid img')?.naturalWidth>0);
  const view=await state(page);
  assert.deepEqual(view.metrics.slice(0,2),['$300.00',units(49n,18)+' ETH']);
  assert.deepEqual(view.cards.map(c=>c.name),['PoPL #1']);
  assert.ok(performance.now()-start<60000);
  secondaryPhase='verified';
  secondaryReads++;
  return view;
}

// Use actual browser request lifetimes, excluding rejected responses, pacing,
// image loading and idle UI time. Server handler overlap is measured separately.
function span(req){
  const t=req.timing();
  assert.ok(t.startTime>0 && t.responseEnd>0);
  return [t.startTime,t.startTime+t.responseEnd];
}

async function run(){
  const spec=JSON.parse(readFileSync(process.argv[2],'utf8'));
  assert.ok(Number.isInteger(spec.port) && spec.port>=1024 && spec.port<=65535);
  assert.ok([spec.wallet,spec.secondary].every(w=>/^0x[0-9a-f]{40}$/.test(w)));
  assert.notEqual(spec.wallet,spec.secondary);
  assert.equal(spec.startUnix,undefined);
  assert.equal(spec.waitExpiry,false);
  assert.deepEqual(spec.actions.map(s=>s.kind),['activate','increase','claim','all','approval']);
  const origin='https://127.0.0.1:'+spec.port;
  phase='tls';
  await pin(spec);
  phase='chrome';
  const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,chromiumSandbox:true,
    args:['--disable-background-networking','--disable-extensions','--disable-sync','--no-proxy-server',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--ignore-certificate-errors-spki-list='+spec.spki]});
  try{
    phase='navigation';
    // Finish both static bootstraps before measuring concurrent API requests.
    const main=await open(browser,origin,false);
    await sleep(1600);
    const other=await open(browser,origin,true);
    phase='portfolio';
    const [view]=await Promise.all([lookup(main.page,spec,main.responses),cancelRead(other,spec.secondary)]);
    const start=performance.now();
    await sleep(2200);
    let lastEntry,second;
    for(const step of spec.actions){
      phase='request';
      action=step.kind;
      if(action==='approval')await sleep(Math.max(0,lastEntry+11000-performance.now()));
      setAction(action);
      const prior=status().posts;
      const parallel=action==='activate'||action==='claim';
      if(parallel){
        await other.page.locator('#owner').fill(spec.secondary);
        await other.page.locator('#owner').focus();
      }
      const [review,read]=await Promise.all([
        choose(main.page,step).then(async reply=>{
          phase='review';
          const {count}=await verify(main.page,spec,view,step,reply);
          return {kind:action,elapsedMs:Math.ceil(performance.now()-reply.start),count};
        }),
        parallel?main.page.waitForRequest(r=>r.method()==='POST').then(()=>readOther(other,spec,view)):null
      ]);
      if(read)second=read;
      if(action==='increase')lastEntry=performance.now();
      assert.equal(status().posts,prior+1);
      assert.ok(!status().fault && !badRequest);
      emit('browser_action',review);
      setAction(undefined);
      action=undefined;
      await sleep(550);
    }
    phase='invalidation';
    // Editing the amount must erase the old unsigned approval immediately.
    const card=main.page.locator('.grid article').filter({has:main.page.getByRole('heading',{name:'PoPL #3',exact:true})});
    await card.getByLabel('Preview activation amount',{exact:true}).fill('101');
    assert.equal(await card.locator('.preview').textContent(),'');
    assert.deepEqual(await state(main.page),view.before);
    assert.deepEqual(await state(other.page),second);
    phase='clear';
    await Promise.all([clear(main.page),clear(other.page)]);
    phase='overlap';
    const windows=reads.map(span);
    const overlapped=posts.map(span).filter(([a,b])=>windows.some(([c,d])=>a<d&&c<b)).length;
    const result=status();
    assert.ok(secondaryReads===2 && secondaryGets>=9 && overlapped>0);
    assert.ok(!result.fault && !badRequest && result.posts===5 && posts.length===5);
    emit('browser_complete',{chrome:browser.version(),gets:result.gets,posts:result.posts,
      elapsedMs:Math.ceil(performance.now()-start),expiryObserved:false,shiftedClock:false,
      secondaryReads,secondaryGets,cancelled:true,retries,overlapped,edited:true,unchanged:true,cleared:true});
  }finally{await browser.close();}
}
run().catch(error=>{
  const line=/(driver|mixed)\.cjs:(\d+):/.exec(error.stack||'');
  emit('browser_refused',{phase,action,secondaryPhase,secondaryGets,secondaryReads,retries,...status(),
    module:line?.[1],line:Number(line?.[2])||null});
  process.exitCode=1;
});
