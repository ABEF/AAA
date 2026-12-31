// Intercept all requests before navigation. Never connect to a site, extension or node.
const {chromium}=require('playwright');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');

function decimal(amount,d=18) {
  const s=String(amount).padStart(d+1,'0');
  return s.slice(0,-d).replace(/\B(?=(\d{3})+(?!\d))/g,',')+'.'+s.slice(-d);
}
function exact(n,d=18){return decimal(n,d).replace(/0+$/,'').replace(/\.$/,'');}

exports.render=async function render(bundle,paths,pins,owner,t,items) {
  const origin='http://127.0.0.1:18786';
  const base=join(bundle,'web','v12');
  const hashes=JSON.parse(readFileSync(join(bundle,'release','popl.json'))).website_sha256;
  const browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,
    args:['--disable-background-networking','--disable-extensions']});
  const errors=[];
  let pages=0,images=0;
  try{
    const context=await browser.newContext({serviceWorkers:'block'});
    await context.addInitScript(stamp=>{
      Date.now=()=>stamp+Math.floor(performance.now());
    },t*1000);
    await context.route('**/*',async route=>{
      const req=route.request(),u=new URL(req.url()),name=u.pathname.slice(1);
      if(u.origin===origin && req.method()==='GET' && !u.search){
        if(name==='release.js')return route.fulfill({contentType:'text/javascript',
          body:'export const RELEASE='+JSON.stringify(pins)+';'});
        if(Object.hasOwn(hashes,name)){
          const data=readFileSync(join(base,name));
          assert.equal(createHash('sha256').update(data).digest('hex'),hashes[name]);
          return route.fulfill({contentType:name.endsWith('.html')?'text/html':
            name.endsWith('.css')?'text/css':'text/javascript',body:data});
        }
        if(name==='favicon.ico')return route.fulfill({status:404});
        if(/^assets\/nfts\/[a-zA-Z0-9_-]+\.svg$/.test(name))
          return route.fulfill({body:readFileSync(join(bundle,'web',name)),contentType:'image/svg+xml'});
        if(Object.hasOwn(paths,u.pathname))return route.fulfill({json:paths[u.pathname]});
      }
      errors.push('unexpected request');
      await route.abort();
    });
    const page=await context.newPage();
    page.on('pageerror',err=>errors.push(err.message));
    page.setDefaultTimeout(120000);
    await page.goto(origin+'/index.html');
    await page.fill('#owner',owner);
    await page.click('#submit');
    for(let start=0;start<items.length;start+=8) {
      if(start)await page.getByRole('button',{name:'Next',exact:true}).click();
      const chunk=items.slice(start,start+8);
      const expected='Positions '+(start+1)+'–'+(start+chunk.length)+' of '+items.length;
      await page.waitForFunction(label=>Array.from(document.querySelectorAll('h2')).some(h=>h.textContent===label)||
        /unavailable|expired/i.test(document.querySelector('#status').textContent),expected);
      assert.equal(await page.getByText(expected,{exact:true}).count(),1,'Page missing or refused');
      await page.waitForFunction(count=>document.querySelectorAll('article img').length===count,chunk.length);
      const cards=await page.locator('article').evaluateAll(nodes=>nodes.map(node=>({
        text:node.textContent,label:node.querySelector('.pill').textContent,
        rows:Array.from(node.querySelectorAll('.row'),row=>Array.from(row.children,e=>e.textContent)),
        title:node.querySelector('h2').textContent,loaded:node.querySelector('img').naturalWidth>0
      })));
      assert.equal(cards.length,chunk.length);
      for(const [i,c] of cards.entries()){
        const item=chunk[i],r=item.principal_return;
        assert.equal(c.title,'PoPL #'+item.mint_ordinal);
        assert(c.loaded);
        images++;
        const row=(name,value)=>assert(c.rows.some(([key,v])=>name===key&&v===value),'missing '+name);
        const has=name=>c.rows.some(([key])=>name===key);
        if(!item.position.activated){
          assert.equal(c.label,'Dormant');
          assert(!has('Rewards to claim')&&!has('Fees generated · 24h')&&!has('Principal · ETH'));
          continue;
        }
        if(item.position.status==='exited'){
          assert.equal(c.label,'LP exited');
          assert(c.text.includes('Royalty rights continue.')&&!has('LP attached'));
          assert(c.text.includes(r.paid?'Principal paid':!r.allocated?'Principal allocation pending':'Principal payout pending'));
          for(const a of r.assets)if(r.allocated)row('Principal · '+a.symbol,exact(a.allocated_raw,a.decimals));
        }else assert(has('LP attached')&&!has('Principal · ETH'));
        let eth=0n,other=0;
        for(const [kind,label] of [['lp','LP'],['royalties','Royalty']])
          for(const a of item.claimable[kind])if(BigInt(a.raw)){
            row(label+' · '+a.symbol,exact(a.raw,a.decimals));
            if(a.symbol==='ETH')eth+=BigInt(a.raw);else other++;
          }
        row('Rewards to claim',exact(eth)+' ETH'+(other?' + tokens':''));
        row('Fees generated · all time','Unavailable');
        if(!eth&&!other)assert(c.text.includes('No funded rewards at this block.'));
      }
      pages++;
    }
    await page.click('#clear');
    assert.equal(await page.locator('article').count(),0);
    assert.deepEqual(errors,[]);
    console.log('Verified pages and artwork',pages,images);
    return {pages,images};
  }finally{await browser.close();}
};
