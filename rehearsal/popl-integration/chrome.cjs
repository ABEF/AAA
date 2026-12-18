// Replay captured plans in an isolated browser. No connection to a wallet or server.
const {chromium}=require('playwright');
const {readFileSync,writeFileSync}=require('node:fs');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,folder,target]=process.argv.slice(2);
const receipt=JSON.parse(readFileSync(join(folder,'result.json')));
const sha=data=>createHash('sha256').update(data).digest('hex');
const manifest=readFileSync(join(root,'release','popl.json'));
assert.equal(sha(manifest),receipt.release);
const allowed=new Map();
for(const [file,hash] of Object.entries(JSON.parse(manifest).website_sha256)){
  if(!file.endsWith('.js'))continue;
  const raw=readFileSync(join(root,'web','v12',file));
  assert.equal(sha(raw),hash);
  allowed.set('/'+file,raw);
}
allowed.set('/inspect.mjs',readFileSync(join(__dirname,'inspect.mjs')));
const origin='http://127.0.0.1:18786';
async function run(){
  const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,
    args:['--disable-background-networking','--disable-extensions']});
  try {
    const context=await browser.newContext({serviceWorkers:'block'});
    const page=await context.newPage();
    const failed=[],received=[],results=[];
    let current;
    await context.route('**/*',async route=>{
      const req=route.request(), url=new URL(req.url());
      if(url.origin===origin && !url.search){
        if(req.method()==='GET' && url.pathname==='/')
          return route.fulfill({contentType:'text/html',body:'<!doctype html><title>Local review</title>'});
        if(req.method()==='GET' && allowed.has(url.pathname))
          return route.fulfill({contentType:'text/javascript',body:allowed.get(url.pathname)});
        if(req.method()==='POST' && url.pathname==='/v1/claims/plan' && current){
          received.push(req.postDataJSON());
          return route.fulfill({json:current});
        }
      }
      failed.push(req.method());
      return route.abort();
    });
    await page.goto(origin);
    for(const [i,batch] of receipt.batches.entries()){
      const input=JSON.parse(readFileSync(join(folder,'private-batch'+i+'.json')));
      current=input.plan;
      delete input.plan;
      const result=await page.evaluate(async data=>{
        const {inspect}=await import('/inspect.mjs');
        const {request}=await import('/transport.js');
        const group=await inspect(location.origin+'/',data);
        data.plan=await request('/v1/claims/plan',new AbortController().signal,group.body);
        const verified=await inspect(location.origin+'/',data);
        const reasons=[];
        for(const mutate of [
          d=>{d.plan.next_batch.transaction.data+='00'},
          d=>{d.plan.next_batch.claim_operations[0].simulated_raw='0'},
          d=>{d.items[0].owner=d.p.vault},
          d=>{d.plan.provenance.block_hash='0x'+'fe'.repeat(32)}
        ]){
          const changed=structuredClone(data);
          mutate(changed);
          try{ await inspect(location.origin+'/',changed); }
          catch(e){ reasons.push(e.message); }
        }
        return {accepted:verified.accepted.length,deferred:verified.deferred.length,reasons,body:group.body};
      },input);
      assert.deepEqual(received[i],result.body);
      assert.equal(result.accepted,batch.accepted);
      assert.equal(result.deferred,batch.selected-batch.accepted);
      assert.equal(result.reasons.length,4);
      delete result.body;
      results.push(result);
    }
    assert.equal(received.length,results.length);
    assert.deepEqual(failed,[]);
    const check={release:receipt.release,chrome:browser.version(),results,public_requests:0,signing:false,
      scope:'Captured plans via intercepted browser transport, exact selection and review modules only'};
    writeFileSync(target,JSON.stringify(check,null,2)+'\n',{flag:'wx'});
    console.log(JSON.stringify(check));
  } finally {await browser.close();}
}
run().catch(e=>{console.error(e.message.slice(0,320));process.exitCode=1;});
