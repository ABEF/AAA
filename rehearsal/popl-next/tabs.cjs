// Local synthetic response replay only. All traffic intercepted, no extension or signer.
const {chromium}=require('playwright');
const {readFileSync,writeFileSync}=require('node:fs');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [site,folder,out]=process.argv.slice(2);
const sha=data=>createHash('sha256').update(data).digest('hex');
const manifest=readFileSync('release/popl.json');
const files=new Map();
for(const [file,hash] of Object.entries(JSON.parse(manifest).website_sha256)){
  const bytes=readFileSync(join(site,'v12',file));
  assert.equal(sha(bytes),hash);
  files.set('/'+file,bytes);
}
const pins=readFileSync(join(folder,'pins.json'));
assert.equal(sha(pins),'ee1108b6281244c9e07b2a6c5feca02889531353b2ea313ed709d48ae42ce508');
const {pin,sha256}=JSON.parse(pins);
const raw=readFileSync(join(folder,'private.json'));
assert.equal(sha(raw),sha256);
const {responses,startedAt}=JSON.parse(raw);
assert.equal(Object.keys(responses).length,35);
const {artwork,owner,...rest}=pin;
files.set('/release.js','export const RELEASE='+JSON.stringify({...rest,review:{}})+';');
const base='http://127.0.0.1:18786';
async function run(){
  const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,
    args:['--disable-background-networking','--disable-extensions']});
  try{
    const context=await browser.newContext({serviceWorkers:'block'});
    const pages=[],views=[],errors=[],log=[];
    // Use the fixture epoch at each tab's first GET. Real timers and elapsed
    // clocks then run uninterrupted. No response timestamps are rewritten.
    await context.addInitScript(stamp=>{
      let start;
      const real=window.fetch.bind(window);
      Date.now=()=>stamp+(start===undefined?0:Math.floor(performance.now()-start));
      window.fetch=(...args)=>{
        if(start===undefined && new URL(args[0],location.origin).pathname==='/v1/protocol')start=performance.now();
        return real(...args);
      };
    },startedAt*1000);
    let injected=false;
    await context.route('**/*',async route=>{
      const req=route.request(), url=new URL(req.url()), path=url.pathname;
      if(url.origin!==base||req.method()!=='GET'||url.search){
        errors.push('unexpected traffic');
        return route.abort();
      }
      if(files.has(path))return route.fulfill({body:files.get(path),contentType:
        path.endsWith('.html')?'text/html':path.endsWith('.css')?'text/css':'text/javascript'});
      if(path.startsWith('/assets/')||path==='/favicon.ico')return route.fulfill({status:404});
      if(!Object.hasOwn(responses,path)){
        errors.push('unknown path');
        return route.abort();
      }
      const i=pages.indexOf(req.frame().page()),v=views[i];
      if(!injected && v.paths.size===1){
        injected=true;
        v.limited=performance.now();
        return route.fulfill({status:429,headers:{'Retry-After':'1'},json:{error:'client_busy'}});
      }
      const at=performance.now();
      if(v.limited&&!v.backoff)v.backoff=at-v.limited;
      if(v.paths.has(path))errors.push('duplicate GET');
      if(!v.paths.size){v.begin=at;assert.equal(path,'/v1/protocol');}
      v.paths.add(path);
      log.push([i,at]);
      v.end=at;
      return route.fulfill({json:responses[path]});
    });
    for(let i=0;i<5;i++){
      const page=await context.newPage();
      pages.push(page);
      views.push({paths:new Set()});
      page.on('pageerror',err=>errors.push(err.message));
      await page.goto(base+'/index.html');
      await page.fill('#owner',owner);
    }
    const start=performance.now();
    const submit=page=>page.evaluate(()=>{
      document.querySelector('#lookup').requestSubmit();
      document.querySelector('#lookup').requestSubmit();
    });
    await Promise.all(pages.slice(0,4).map(submit));
    const extra=pages[4];
    await submit(extra);
    await extra.fill('#owner','');
    assert.equal(await extra.locator('#submit').isDisabled(),false);
    for(const page of pages.slice(0,4)){
      await page.waitForFunction(()=>/Confirmed block|unavailable|expired/i.test(document.querySelector('#status').textContent),
                                 undefined,{timeout:390000});
      const status=await page.textContent('#status');
      assert.match(status,/1000 NFTs .*Confirmed block 99/);
      assert.equal(await page.locator('.grid > *').count(),8);
      assert.equal(await page.locator('#submit').isDisabled(),false);
      const totals=await page.locator('.metrics strong').allTextContents();
      assert.equal(totals[0],'$2,500,000.00');
      assert.equal(totals[1],'0.000000000000096 ETH');
    }
    assert.equal(views[4].paths.size,0);
    assert.deepEqual(errors,[]);
    const rows=views.slice(0,4).map((v,i)=>({tab:i,gets:v.paths.size,
      queueMs:Math.round(v.begin-start),readMs:Math.round(v.end-v.begin),retryMs:Math.round(v.backoff||0)}));
    assert.ok(rows.every(v=>v.gets===35&&v.readMs<120000));
    assert.equal(rows.filter(v=>v.retryMs>=990).length,1);
    assert.equal(log.filter(([id],i)=>i===0||log[i-1][0]!==id).length,4);
    const result={release:sha(manifest),fixture:sha256,browser:browser.version(),rows,
      getStartsMs:log.map(([,t])=>Math.round(t-start)),cancelledGets:0,postCount:0,
      scope:'Four tabs replay the same historical 1000-NFT fixture at its recorded epoch. Real elapsed delays. One busy response injected. No live RPC.'};
    writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
    console.log(JSON.stringify(rows));
  }finally{await browser.close();}
}
run().catch(e=>{console.error(e.message);process.exitCode=1;});
