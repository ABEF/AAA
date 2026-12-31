// Historical frames only. Real controller and rendering, replay clock and synthetic marks.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {readFileSync,writeFileSync}=require('node:fs');
const {createHash}=require('node:crypto');
const {join}=require('node:path');
const [bundle,input,output]=process.argv.slice(2);
const frames=JSON.parse(readFileSync(input));
const hashes=JSON.parse(readFileSync(join(bundle,'release','popl.json'))).website_sha256;
const cards=f=>Object.entries(f.paths).filter(([k])=>k.includes('/card/')).map(([,c])=>c);
const period=['last_24h','all_time'];
const components=['lp_individual_raw','lp_collective_raw','royalties_raw'];
const claim=(c,k,a)=>BigInt(c.claimable[k].find(r=>r.asset===a)?.raw||0);
const format=(n,d)=>{
  const digits=String(n).padStart(1+d,'0'),fraction=digits.slice(-d).replace(/0+$/,'');
  return BigInt(digits.slice(0,-d)).toLocaleString('en-US')+(fraction?'.'+fraction:'');
};
function value(frame,rows){
  let sum=0n;
  for(const r of rows){
    const price=frame.prices[r.symbol];
    for(const field of components){
      const amount=BigInt(r[field]);
      if(price===null&&amount)return 'Unavailable';
      sum+=(amount*BigInt(price||0))/10n**BigInt(r.decimals);
    }
  }
  if(sum&&sum<10n**16n)return '<$0.01';
  const dollars=String((sum+5000000000000000n)/10000000000000000n).padStart(3,'0');
  return '$'+dollars.slice(0,-2)+'.'+dollars.slice(-2);
}
function verify(frame){
  const nfts=cards(frame);
  const agg=Object.entries(frame.paths).find(([p])=>p.includes('/aggregate/'))[1].earnings;
  for(const e of [agg,...nfts.map(c=>c.card_earnings)]){
    assert.equal(e.window.after_timestamp_exclusive,frame.stamp-86400);
    assert.equal(e.window.through_timestamp_inclusive,frame.stamp);
  }
  for(const p of period)for(const r of agg[p])for(const field of components){
    const total=nfts.reduce((s,c)=>s+BigInt(c.card_earnings[p].find(v=>v.asset===r.asset)[field]),0n);
    assert.equal(total,BigInt(r[field]));
  }
  let eth=0n;
  for(const c of nfts){
    for(const r of c.card_earnings.all_time){
      const a=r.asset,paid=c.previously_claimed.assets.find(v=>v.asset===a);
      assert.equal(BigInt(r.lp_individual_raw)+BigInt(r.lp_collective_raw),claim(c,'lp',a)+BigInt(paid.lp_raw));
      assert.equal(BigInt(r.royalties_raw),claim(c,'royalties',a)+BigInt(paid.royalties_raw));
      if(a===frame.pins.lpAssets[0])eth+=claim(c,'lp',a)+claim(c,'royalties',a);
    }
  }
  return ['$0.00',format(eth,18)+' ETH',...period.map(p=>value(frame,agg[p]))];
}
async function run(){
  const origin='http://127.0.0.1:18480';
  const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,
    args:['--disable-background-networking','--disable-extensions','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
  const checks=[],refusals=[];
  let frame=frames[0],pages=0;
  try {
    let context,page;
    const bad=[];
    let seen=[],mode;
    async function read(f,failure){
      frame=f;seen=[];mode=failure;
      if(!page){
        context=await browser.newContext({serviceWorkers:'block'});
        await context.addInitScript(stamp=>{Date.now=()=>stamp+Math.floor(performance.now());},f.stamp*1000);
        await context.route('**/*',async route=>{
          const req=route.request(),u=new URL(req.url()),name=u.pathname.slice(1);
          if(req.method()==='GET' && u.origin===origin && !u.search){
            if(name==='release.js')return route.fulfill({contentType:'text/javascript',body:'export const RELEASE='+JSON.stringify(f.pins)+';'});
            if(Object.hasOwn(hashes,name)){
              const data=readFileSync(join(bundle,'web','v12',name));
              assert.equal(createHash('sha256').update(data).digest('hex'),hashes[name]);
              return route.fulfill({contentType:name.endsWith('.html')?'text/html':name.endsWith('.css')?'text/css':'text/javascript',body:data});
            }
            if(name==='favicon.ico')return route.fulfill({status:204});
            if(/^assets\/nfts\/[a-zA-Z0-9_-]+\.svg$/.test(name))
              return route.fulfill({body:readFileSync(join(bundle,'web',name)),contentType:'image/svg+xml'});
            if(name.startsWith('v1/')){
              seen.push(u.pathname);
              if(mode==='service busy'&&name.includes('/card/'))return route.fulfill({status:503,headers:{'Retry-After':'10'}});
              if(Object.hasOwn(frame.paths,u.pathname))return route.fulfill({json:frame.paths[u.pathname]});
            }
          }
          bad.push('unexpected');await route.abort();
        });
        page=await context.newPage();pages++;
        page.on('pageerror',()=>bad.push('script'));
        await page.goto(origin+'/index.html');
        await page.fill('#owner',f.owner);
      }
      await page.evaluate(()=>document.querySelector('#lookup').requestSubmit());
      await page.waitForFunction(()=>!document.querySelector('#submit').disabled,undefined,{timeout:16000});
      assert.deepEqual(bad,[]);
      assert.equal(new Set(seen).size,seen.length);
      const metrics=await page.locator('.metrics strong').allTextContents();
      const dom=await page.locator('article').evaluateAll(nodes=>nodes.map(node=>({
        title:node.querySelector('h2').textContent,rows:Array.from(node.querySelectorAll('.row'),row=>Array.from(row.children,e=>e.textContent))
      })));
      if(failure){
        assert.match(await page.textContent('#status'),/unavailable/);
        assert.equal(dom.length,0);assert.equal(metrics.length,0);
        refusals.push(failure);return;
      }
      const nfts=cards(f);
      assert.deepEqual(metrics,verify(f));
      assert.equal(seen.length,3+nfts.length);
      assert.equal(dom.length,nfts.length);
      for(const c of nfts){
        const {rows}=dom.find(r=>r.title==='PoPL #'+c.mint_ordinal);
        for(const [i,title] of ['Fees generated · 24h','Fees generated · all time'].entries()){
          const matched=rows.filter(([k])=>k===title).map(r=>r[1]);
          assert.deepEqual(matched,c.position.activated?[value(f,c.card_earnings[period[i]])]:[]);
        }
        for(const [category,label] of [['lp','LP'],['royalties','Royalty']])for(const r of c.claimable[category]){
          const shown=rows.filter(([k])=>k===label+' · '+r.symbol).map(r=>r[1]);
          assert.deepEqual(shown,BigInt(r.raw)?[format(BigInt(r.raw),r.decimals)]:[]);
        }
      }
      checks.push({name:f.name,ordinals:nfts.map(c=>c.mint_ordinal),metrics});
    }
    await read(frames[0]);
    await context.close();page=null;
    for(const f of frames.slice(1)){
      assert.deepEqual(f.pins,frames[1].pins);
      await read(f);
    }
    for(const [cause,change] of [
      ['unknown profile',f=>f.paths['/v1/protocol'].fixed_block_card_profile=true],
      ['missing earnings',(f,c)=>delete c.card_earnings],
      ['wrong owner',(f,c,e)=>e.owner=f.pins.vault],
      ['wrong token',(f,c,e)=>e.token_id=cards(f)[1].token_id],
      ['orphaned hash',(f,c,e)=>e.provenance.block_hash=cards(frames[1])[0].card_earnings.provenance.block_hash],
      ['inconsistent price',(f,c,e)=>e.all_time[0].current_price.usd_per_token_18='1'],
      ['partial history',(f,c,e)=>e.window.after_timestamp_exclusive++],
      ['service busy',()=>{}]
    ]){
      const f=structuredClone(frames.at(-1)),c=cards(f)[0];
      change(f,c,c.card_earnings);
      await read(f,cause);
    }
    writeFileSync(output,JSON.stringify({chrome:browser.version(),pages,checks,refusals}),{flag:'wx'});
  }finally{await browser.close();}
}
run().catch(e=>{console.error(e.name,e.stack.split('\n').filter(x=>x.includes('marks.cjs:')).join('\n'));process.exitCode=1;});
