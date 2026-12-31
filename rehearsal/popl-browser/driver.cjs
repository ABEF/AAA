// Real packaged browser over a private HTTPS loopback transport. No request interception,
// wallet, extension, external provider, transaction submission or persistent browser profile.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {createHash,X509Certificate}=require('node:crypto');
const tls=require('node:tls');
const {setTimeout:sleep}=require('node:timers/promises');

const ETH='0x'+'0'.repeat(40);
const paths={claim:'/v1/transactions/prepare',all:'/v1/claims/plan',
             entry:'/v1/activation/prepare'};
const forms={activate:'Preview activation',increase:'Preview growth',approval:'Preview activation',
             claim:'Preview claim',all:'Preview claim all'};
const emit=(stage,fields={})=>console.log(JSON.stringify({stage,...fields}));
let phase='inputs', action, lastStatus, gets=0, posts=0, fault;
const fail=label=>{fault??=label;};

// Independently authenticate the forwarded certificate and IP before launching Chrome.
// The only browser certificate exception is this single-use public key.
async function pin({caPem,spki,port}){
  const cert=new X509Certificate(caPem);
  const digest=createHash('sha256').update(cert.publicKey.export({format:'der',type:'spki'})).digest('base64');
  assert.equal(digest,spki);
  assert.equal(cert.checkIP('127.0.0.1'),'127.0.0.1');
  await new Promise((ok,reject)=>{
    const socket=tls.connect({host:'127.0.0.1',port,ca:caPem,minVersion:'TLSv1.2',rejectUnauthorized:true});
    socket.setTimeout(8000,()=>socket.destroy(new Error('tls timeout')));
    socket.once('error',reject);
    socket.once('secureConnect',()=>{
      const valid=socket.authorized && socket.getPeerCertificate().raw.equals(cert.raw);
      socket.destroy();
      valid?ok():reject(new Error('tls identity'));
    });
  });
}

function units(raw,decimals){
  const digits=String(raw).padStart(decimals+1,'0'),end=digits.length-decimals;
  const part=digits.slice(end).replace(/0+$/,'');
  return BigInt(digits.slice(0,end)).toLocaleString('en-US')+(part?'.'+part:'');
}
function usd(raw){
  const n=BigInt(raw);
  if(n>0n && n<10n**16n)return '<$0.01';
  const cents=(n+5n*10n**15n)/10n**16n;
  return '$'+(cents/100n).toLocaleString('en-US')+'.'+String(cents%100n).padStart(2,'0');
}
async function state(page){
  return page.evaluate(()=>({
    metrics:[...document.querySelectorAll('.metrics strong')].map(e=>e.textContent),
    cards:[...document.querySelectorAll('.grid article')].map(e=>({
      name:e.querySelector('h2').textContent,stage:e.querySelector('.pill').textContent,
      image:e.querySelector('img')?.src,
      balances:[...e.querySelectorAll(':scope > .row, details .row')].map(n=>n.textContent)
    }))
  }));
}
async function rows(locator){
  return locator.locator(':scope > .row').evaluateAll(nodes=>
    nodes.map(r=>[...r.children].map(c=>c.textContent)));
}

function watch(page,origin){
  const responses=[];
  page.on('pageerror',()=>fail('page_script'));
  page.on('websocket',()=>fail('websocket'));
  page.on('requestfailed',()=>fail('request_failed'));
  page.on('request',req=>{
    const u=new URL(req.url());
    if(u.origin!==origin || u.search || u.hash || req.redirectedFrom())fail('origin');
    if(req.method()==='POST'){
      posts++;
      if(u.pathname!==(paths[action]??paths.entry) || !action)fail('unexpected_post');
    }else if(req.method()!=='GET')fail('method');
    else if(u.pathname.startsWith('/v1/'))gets++;
  });
  page.on('response',resp=>{
    const path=new URL(resp.url()).pathname;
    if(!path.startsWith('/v1/')){
      if(resp.status()!==200 && path!=='/favicon.ico')fail('static_asset');
      return;
    }
    lastStatus=resp.status();
    if(resp.status()===429 && resp.request().method()==='GET')return;
    if(resp.status()!==200)fail('http_status');
    const h=resp.headers();
    if(h['cache-control']!=='no-store'||h['x-content-type-options']!=='nosniff')fail('api_headers');
    if(resp.request().method()==='GET')responses.push({path,resp});
  });
  return responses;
}

async function lookup(page,spec,responses){
  const {wallet,expected}=spec;
  await page.locator('#owner').fill(wallet);
  const start=performance.now();
  await page.locator('#submit').click();
  await page.waitForFunction(()=>!document.querySelector('#submit').disabled,null,{timeout:120000});
  const elapsedMs=Math.ceil(performance.now()-start);
  assert.ok(elapsedMs<120000 && !fault);
  const status=await page.locator('#status').textContent();
  assert.ok(status.startsWith(expected.size+' NFTs · Chain ')&&status.includes('Confirmed block '+expected.block+' ·'));
  const summary=await responses.find(x=>x.path.includes('/summary-all/')).resp.json();
  assert.equal(summary.wallet,wallet);
  assert.equal(summary.verified_count,expected.size);
  assert.equal(summary.provenance.block_number,expected.block);
  const cards=[];
  for(const {path,resp} of responses.filter(r=>r.path.includes('/card/at/'))){
    const c=await resp.json();
    assert.equal(c.owner,wallet);
    assert.equal(c.provenance.block_hash,summary.provenance.block_hash);
    assert.equal(c.card_earnings.window.through_timestamp_inclusive-c.card_earnings.window.after_timestamp_exclusive,86400);
    cards.push(c);
  }
  assert.equal(cards.length,Math.min(8,expected.size));
  assert.deepEqual(cards.map(c=>c.token_id),summary.token_ids.slice(0,8));
  await page.waitForFunction(n=>[...document.querySelectorAll('.grid img')].filter(i=>i.complete&&i.naturalWidth).length===n,
                             cards.length,{timeout:15000});
  const before=await state(page);
  assert.deepEqual(before.cards.map(c=>c.name),cards.map(c=>'PoPL #'+c.mint_ordinal));
  assert.equal(before.metrics[0],usd(summary.summary.lp_usd_18));
  assert.equal(before.metrics[1],units(summary.summary.claimable_eth_wei,18)+' ETH');
  assert.equal(summary.summary.lp_usd_18,String(700n*10n**18n));
  assert.equal(summary.summary.claimable_eth_wei,'40');
  assert.ok(!fault && !posts);
  emit('browser_ready',{elapsedMs,gets,cards:cards.length});
  return {before,cards,summary};
}

async function choose(page,step){
  const group=step.kind==='all';
  const box=group?page.locator('section.claims'):page.locator('.grid article').filter({
    has:page.getByRole('heading',{name:'PoPL #'+step.ordinal,exact:true})});
  const label=forms[step.kind];
  if(group){
    await box.getByLabel('Include balances under $1').check();
    await box.getByLabel('Include tokens without a USD price').check();
  }else{
    const select=box.getByLabel(label+' currency',{exact:true});
    if(step.kind==='claim')await select.selectOption({index:step.choice??0});
    else {
      await select.selectOption({label:step.kind==='approval'?'ZZZ':'ETH'});
      await box.getByLabel(label+' amount',{exact:true}).fill(step.amount);
    }
  }
  const start=performance.now();
  const [response]=await Promise.all([
    page.waitForResponse(r=>r.request().method()==='POST',{timeout:31000}),
    box.getByRole('button',{name:label,exact:true}).click()
  ]);
  assert.equal(response.status(),200);
  assert.equal(new URL(response.url()).pathname,paths[step.kind]??paths.entry);
  const body=response.request().postDataJSON(), answer=await response.json();
  const output=box.locator('.preview');
  await output.locator('strong').waitFor({state:'visible',timeout:31000});
  return {start,output,body,answer};
}

async function verify(page,spec,view,step,reply){
  const {output,body,answer}=reply;
  const group=step.kind==='all', claim=group||step.kind==='claim';
  const draft=group?answer.next_batch:answer;
  const a=draft.provenance,gas=draft.network_gas;
  assert.equal(body.wallet,spec.wallet);
  assert.equal(draft.transaction.from,spec.wallet);
  assert.ok(a.block_number>=view.summary.provenance.block_number && a.eip1898_require_canonical);
  if(a.block_number===spec.expected.block)assert.equal(a.block_hash,view.summary.provenance.block_hash);
  assert.ok(gas.full_twenty_percent_headroom && gas.includes_all_network_components);
  assert.equal(gas.configured_gas_limit,claim?'12000000':'32000000');
  assert.equal(BigInt(gas.suggested_limit),(BigInt(gas.estimated_units)*120n+99n)/100n);
  const display=Object.fromEntries(await rows(output));
  assert.equal(display['Gas budget'],units(BigInt(gas.suggested_limit)*BigInt(gas.price_wei),18)+' ETH');
  assert.equal(display['Portfolio block'],String(spec.expected.block));
  assert.equal(display['Preview block'],String(a.block_number));
  assert.equal(display[group?'Claim router':'To'],draft.transaction.to);
  const text=await output.textContent();
  assert.ok(text.includes(' · unsigned') && text.includes('Expires '));
  const until=1000*Math.min(draft.expires_at,view.summary.provenance.block_timestamp+120);
  const now=await page.evaluate(()=>Date.now());
  assert.ok(now<until && draft.expires_at<=draft.prepared_at+60);
  const selected=view.cards.find(c=>c.mint_ordinal===step.ordinal);
  let count=1;
  if(claim){
    if(group)assert.ok(answer.automatic_submission===false && answer.replan_after_confirmation===true);
    const ops=draft.claim_operations;
    count=ops.length;
    assert.ok(count>0 && count<=32 && draft.simulation.succeeded && !draft.simulation.balance_overrides);
    const key=(id,royalty,asset)=>JSON.stringify([id,royalty,asset]);
    const required=group?view.cards.filter(c=>c.position.activated).flatMap(c=>
      ['lp','royalties'].flatMap(kind=>c.claimable[kind].filter(b=>b.available&&b.asset_verified&&BigInt(b.raw)>0n)
        .map(b=>key(c.token_id,kind==='royalties',b.asset)))):[key(selected.token_id,false,ETH)];
    assert.equal(new Set(required).size,group?4:1);
    assert.deepEqual(ops.map(o=>key(o.token_id,o.royalty,o.asset)).sort(),required.sort());
    const details=[],totals=new Map();
    for(const op of ops){
      const c=view.cards.find(x=>x.token_id===op.token_id);
      assert.ok(c.position.activated && (group||c===selected));
      const source=c.claimable[op.royalty?'royalties':'lp'].find(x=>x.asset===op.asset);
      assert.ok(source.available && BigInt(source.raw)>0n);
      assert.equal(op.view_raw,source.raw);
      assert.equal(op.simulated_raw,source.raw);
      const value=units(source.raw,source.decimals)+' '+source.symbol;
      if(group){
        details.push(['#'+c.mint_ordinal+' · '+(op.royalty?'Royalty':'LP'),value]);
        const sum=totals.get(source.asset)??{source,total:0n};
        sum.total+=BigInt(source.raw);
        totals.set(source.asset,sum);
      }else assert.equal(display.Amount,value);
    }
    if(group){
      assert.deepEqual(await rows(output.locator('details').first()),details);
      for(const {source,total} of totals.values())assert.equal(display[source.symbol],units(total,source.decimals));
    }
  }else{
    const approval=step.kind==='approval';
    const amount=BigInt(step.amount)*10n**18n;
    assert.equal(body.token_id,selected.token_id);
    assert.equal(body.action,approval?'activate':step.kind);
    assert.equal(body.amount_in,String(amount));
    assert.equal(display.Amount,units(amount,18)+(approval?' ZZZ':' ETH'));
    if(approval){
      assert.equal(draft.kind,'approval_required');
      assert.equal(draft.approval_steps[0].amount_raw,body.amount_in);
      assert.equal(draft.approval_steps[0].spender,display.Spender);
      assert.equal(draft.contribution,null);
      assert.equal(BigInt(draft.transaction.value),0n);
    }else{
      assert.equal(body.source_asset,ETH);
      assert.equal(BigInt(draft.transaction.value),amount);
      assert.equal(draft.kind,'activation_transaction');
      assert.equal(display['Added LP estimate'],usd(draft.contribution.marginal_deployed_usd_18));
      assert.equal(display['Loss limit'],draft.execution_limit_bps/100+'%');
    }
  }
  assert.deepEqual(await state(page),view.before);
  return {count,until};
}

async function run(){
  const spec=JSON.parse(readFileSync(process.argv[2],'utf8'));
  assert.ok(Number.isInteger(spec.port)&&spec.port>=1024&&spec.port<=65535);
  assert.ok(/^0x[0-9a-f]{40}$/.test(spec.wallet));
  assert.ok(spec.actions.length>=1&&spec.actions.length<=6&&spec.actions.every(x=>Object.hasOwn(forms,x.kind)));
  const origin='https://127.0.0.1:'+spec.port;
  phase='tls';
  await pin(spec);
  phase='chrome';
  const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,chromiumSandbox:true,
    args:['--disable-background-networking','--disable-extensions','--disable-sync','--no-proxy-server',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--ignore-certificate-errors-spki-list='+spec.spki]});
  try{
    const ctx=await browser.newContext({serviceWorkers:'block',acceptDownloads:false});
    assert.equal(spec.startUnix,undefined);
    const page=await ctx.newPage();
    page.setDefaultTimeout(7500);
    const responses=watch(page,origin);
    phase='navigation';
    await page.goto(origin+'/v12/index.html',{timeout:25000});
    assert.ok(await page.evaluate(()=>window.isSecureContext && !window.ethereum));
    phase='portfolio';
    const view=await lookup(page,spec,responses);
    const start=performance.now(),slots={claim:[],entry:[]};
    await sleep(2200);
    let final;
    for(const step of spec.actions){
      action=step.kind;
      const service=paths[action]?'claim':'entry';
      const queue=slots[service];
      if(queue.length>=2)await sleep(Math.max(0,queue[queue.length-1]+11000-performance.now()));
      phase='request';
      const prior=posts;
      const reply=await choose(page,step);
      queue.push(performance.now());
      assert.equal(posts,prior+1);
      phase='review';
      final=await verify(page,spec,view,step,reply);
      assert.ok(!fault);
      emit('browser_action',{kind:action,elapsedMs:Math.ceil(performance.now()-reply.start),count:final.count});
      action=undefined;
      await sleep(550);
    }
    if(spec.waitExpiry){
      phase='expiry';
      await page.waitForFunction(()=>document.querySelector('#view').textContent.includes('Preview expired.'),
                                 null,{timeout:63000});
      assert.ok(await page.evaluate(()=>Date.now())>=final.until);
      assert.deepEqual(await state(page),view.before);
    }
    phase='clear';
    await page.locator('#clear').click();
    assert.equal(await page.locator('#view').textContent(),'');
    assert.ok(posts===spec.actions.length && !fault);
    emit('browser_complete',{chrome:browser.version(),gets,posts,elapsedMs:Math.ceil(performance.now()-start),
       expiryObserved:!!spec.waitExpiry,shiftedClock:spec.startUnix!==undefined,unchanged:true,cleared:true});
  }finally{await browser.close();}
}
module.exports={pin,emit,lookup,watch,choose,verify,units,state,setAction:kind=>{action=kind;},
  status:()=>({fault,gets,posts,lastStatus})};
if(require.main===module)run().catch(error=>{
  const line=/driver\.cjs:(\d+):/.exec(error.stack||'')?.[1];
  emit('browser_refused',{phase,action,gets,posts,lastStatus,fault,line:Number(line)||null});
  process.exitCode=1;
});
