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
      let gets=0;
      page.on('pageerror',()=>faults.push('script'));
      page.on('request',req=>{
        const url=new URL(req.url());
        if(url.origin!==origin||req.method()!=='GET')faults.push('unexpected');
        if(url.pathname.startsWith('/v1/'))gets++;
      });
      page.on('response',resp=>{
        if(![200,429].includes(resp.status()))faults.push(resp.status());
      });
      await page.goto(origin+'/v12/index.html');
      await page.fill('#owner',wallet);
      return {page,faults,count:()=>gets};
    }));
    const start=performance.now();
    const results=await Promise.all(pages.map(async ({page,faults,count},i)=>{
      await page.evaluate(()=>document.querySelector('#lookup').requestSubmit());
      await page.waitForFunction(()=>!document.querySelector('#submit').disabled,undefined,{timeout:120000});
      const status=await page.textContent('#status');
      const metrics=await page.locator('.metrics strong').allTextContents();
      const cards=await page.locator('.grid > *').count();
      if(cards===8)await page.waitForFunction(()=>[...document.querySelectorAll('.grid img')].filter(x=>x.complete&&x.naturalWidth).length===8,undefined,{timeout:15000});
      const {size,lp,eth}=spec[i];
      const confirmed=status.includes(size+' NFTs')&&status.includes('Confirmed block 99');
      const exact=metrics[0]===lp && metrics[1]===eth;
      return {ms:Math.ceil(performance.now()-start),gets:count(),cards,confirmed,exact,faults};
    }));
    writeFileSync(process.argv[3],JSON.stringify({chrome:browser.version(),results}),{flag:'wx'});
    for(const result of results)assert.ok(result.confirmed&&result.exact&&result.cards===8&&
      result.ms<120000&&result.gets===35&&!result.faults.length);
  }finally{await browser.close();}
}
run().catch(e=>{console.error(e.name, 'browser check failed');process.exitCode=1;});
