// Real loopback navigation. No request interception, extensions, clock override or signing.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {writeFileSync,readFileSync}=require('node:fs');
const spec=JSON.parse(readFileSync(process.argv[2]));
async function run(){
  const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,
    args:['--disable-background-networking','--disable-extensions','--disable-sync',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
  try {
    const pages=await Promise.all(spec.map(async ({port,wallet})=>{
      const origin='http://127.0.0.1:'+port;
      const ctx=await browser.newContext({serviceWorkers:'block'});
      const page=await ctx.newPage();
      const faults=[];
      let gets=0,busy=0,admitted=null;
      page.on('pageerror',()=>faults.push('script'));
      page.on('request',req=>{
        const url=new URL(req.url());
        if(url.origin!==origin||req.method()!=='GET')faults.push('unexpected');
        if(url.pathname.startsWith('/v1/'))gets++;
      });
      page.on('response',resp=>{
        if(resp.status()===429)busy++;
        else if(resp.status()!==200)faults.push(resp.status());
        else if(resp.url().endsWith('/v1/protocol'))admitted=performance.now();
      });
      await page.goto(origin+'/v12/index.html');
      await page.fill('#owner',wallet);
      return {page,faults,counts:()=>({gets,busy,admitted})};
    }));
    const start=performance.now();
    const results=await Promise.all(pages.map(async ({page,faults,counts},i)=>{
      await page.evaluate(()=>document.querySelector('#lookup').requestSubmit());
      await page.waitForFunction(()=>!document.querySelector('#submit').disabled,undefined,{timeout:235000});
      const status=await page.textContent('#status');
      const metrics=await page.locator('.metrics strong').allTextContents();
      const cards=await page.locator('.grid > *').count();
      if(cards===8)await page.waitForFunction(()=>[...document.querySelectorAll('.grid img')].filter(x=>x.complete&&x.naturalWidth).length===8,undefined,{timeout:15000});
      const {size,lp,eth}=spec[i];
      const confirmed=status.includes(size+' NFTs')&&/Confirmed block (99|10[0-9]) /.test(status);
      const exact=metrics[0]===lp && metrics[1]===eth;
      const {gets,busy,admitted}=counts();
      const elapsed=Math.ceil(performance.now()-start);
      if(confirmed&&exact&&cards===8){
        const proof=await page.request.get('http://127.0.0.1:'+spec[i].port+'/verified');
        assert.equal(proof.status(),200);
      }
      return {ms:elapsed,protocolMs:admitted?Math.ceil(admitted-start):null,gets,busy,cards,confirmed,exact,faults};
    }));
    writeFileSync(process.argv[3],JSON.stringify({chrome:browser.version(),results}),{flag:'wx'});
    for(const result of results)assert.ok(result.confirmed&&result.exact&&result.cards===8&&
      result.gets-result.busy===27&&result.busy<=6&&!result.faults.length);
  }finally{await browser.close();}
}
run().catch(e=>{console.error(e.name, 'browser check failed');process.exitCode=1;});
