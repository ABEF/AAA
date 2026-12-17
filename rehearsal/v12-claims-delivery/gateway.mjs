// An ephemeral, loopback-only gateway double. No public pin, proxy or service.
import {createRequire} from 'node:module';
import {createServer} from 'node:http';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const {chromium}=createRequire(import.meta.url)('playwright');
const [site,content,source,out]=process.argv.slice(2);
const sha=x=>createHash('sha256').update(x).digest('hex');
const manifest=readFileSync(join(content,'SHA256-manifest.json'));
assert.equal(sha(manifest),'86a01a5af3197e7009b961eb99e43e1f2ddcce8e4bd13da0fa35bff15a6adb70');
const {files}=JSON.parse(manifest);
const root='bafybeih6opdesrpb6hvle5ccui6ojfyaxgwawgfwi6mft4t2hopji6cxwy';
const prefix='/ipfs/'+root+'/';
const raw=readFileSync(join(source,'private-rendered.jsonl'));
assert.equal(sha(raw),'ec2dd1d3f9dbb600f8068349a098123de0d0131ba38c8451f04a891bfbd5b59e');
const order=readFileSync('evidence/v12-sale-content-20261213/ORDER.csv','utf8').trim().split(/\r?\n/).slice(1);
const names=new Set(),ids=new Set(),hashes={};
const list=raw.toString().trimEnd().split('\n').map((line,i)=>{
  const [ordinal,stage,id,m]=JSON.parse(line);
  const state=['dormant','activated','enhanced','singularity','lp_exited'][stage];
  assert.equal(ordinal,Math.floor(i/5)+1);
  assert.equal(stage,i%5);
  const [n,rarity,weight,base]=order[ordinal-1].split(',');
  assert.equal(n,String(ordinal));
  assert.equal(m.name,'PoPL #'+id);
  ids.add(id);
  const stem=base+'-'+(stage===4?'activated':state);
  const image=stem+'.svg',metadata='metadata/'+stem+'.json';
  assert.equal(m.image,'ipfs://'+root+'/'+image);
  assert.equal(m.lp_exited,stage===4);
  assert.equal(m.royalty_activated,stage>0);
  assert.equal(m.attributes.find(row=>row.trait_type==='Rarity').value,rarity);
  assert.equal(m.attributes.find(row=>row.trait_type==='NFT-sale royalty weight').value,Number(weight));
  names.add(image);
  assert(files[image].bytes>0 && files[image].bytes<=1048576);
  return {ordinal,stage:state,image,metadata,pin:files[metadata].sha256,weight:Number(weight)};
});
assert.deepEqual([list.length,ids.size,names.size],[5000,1000,2168]);
const modules=['v12/art.js','v12/catalog.js','v12/reader.js','v12/transport.js','deployment-source9.js'];
const buffers=new Map(modules.map(f=>{
  const data=readFileSync(join(site,f));
  hashes[f]=sha(data);
  return ['/'+f,data];
}));
let mode='offline',unexpected=0;
const counts={main:0,backup:0,metadata:0};
const server=createServer((req,res)=>{
  function send(status,type,bytes){
    res.writeHead(status,{'Content-Type':type,'Cache-Control':'no-store'});
    res.end(bytes);
  }
  const path=req.url;
  if(req.method!=='GET'||req.headers.host!==server.address().address+':'+server.address().port){
    unexpected++;
    return send(403,'text/plain','');
  }
  if(path==='/')return send(200,'text/html','<link rel="icon" href="data:,">');
  if(buffers.has(path))return send(200,'text/javascript',buffers.get(path));
  const main=path.startsWith('/assets/nfts/');
  const file=main?path.slice(13):path.startsWith(prefix)?path.slice(prefix.length):'';
  if(!Object.hasOwn(files,file)||!(/^(metadata\/[a-z-]+\.json|[a-z-]+\.svg)$/.test(file))){
    unexpected++;
    return send(404,'text/plain','');
  }
  if(file.endsWith('.json')){
    counts.metadata++;
    if(mode==='badJSON')return send(200,'application/json','{"image":"../wrong.svg"}');
    return send(200,'application/json',readFileSync(join(content,file)));
  }
  counts[main?'main':'backup']++;
  if(main && mode==='offline')return send(503,'text/plain','');
  if(main && mode==='delay')return;
  if(main && mode==='redirect'){res.writeHead(302,{Location:'/forbidden'});return res.end();}
  if(main && mode==='oversize')return send(200,'image/svg+xml',Buffer.alloc(1048577));
  if(main && mode==='mime')return send(200,'text/html',readFileSync(join(content,file)));
  if(mode==='both' || main && mode==='corrupt')return send(200,'image/svg+xml','<svg/>');
  send(200,'image/svg+xml',readFileSync(join(content,file)));
});
await new Promise((ok,fail)=>server.once('error',fail).listen(0,'127.0.0.1',ok));
let browser;
try{
  const origin='http://127.0.0.1:'+server.address().port;
  browser=await chromium.launch({executablePath:process.env.POPL_CHROME,headless:true,
    args:['--disable-background-networking']});
  const page=await browser.newPage({serviceWorkers:'block'});
  await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  await page.goto(origin+'/');
  await page.evaluate(async root=>{
    const art=await import('/v12/art.js');
    const {bytes,decode}=await import('/v12/transport.js');
    if(art.ARTWORK_CID!==root)throw Error('Root');
    window.metadata=async row=>{
      const buf=await bytes('/ipfs/'+root+'/'+row.metadata,new AbortController().signal,1048576);
      const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buf)),
        b=>b.toString(16).padStart(2,'0')).join('');
      if(h!==row.pin)throw Error('Digest');
      const ref=decode(new TextDecoder('utf-8',{fatal:true}).decode(buf));
      if(ref.image!=='../'+row.image || ref.properties.example!==true ||
         ref.properties.royalty_multiplier!==row.weight)throw Error('Reference');
    };
    window.image=async(row,expected,rootOverride=root)=>{
      if(art.imageName(row)!==row.image)throw Error('Mapping');
      const result=await art.picture(row,new AbortController().signal,rootOverride);
      if(result.backup!==expected)throw Error('Route');
      const img=new Image(),url=URL.createObjectURL(result.blob);
      try{
        img.src=url;
        await img.decode();
        if(!(img.naturalWidth && img.naturalHeight))throw Error('Empty image');
      }finally{URL.revokeObjectURL(url);}
    };
  },root);
  for(let i=0;i<list.length;i+=100){
    await page.evaluate(async rows=>{
      for(let j=0;j<rows.length;j+=6)
        await Promise.all(rows.slice(j,j+6).map(async row=>{
          await window.metadata(row);
          await window.image(row,true);
        }));
    },list.slice(i,i+100));
    if((i+100)%1000===0)console.log('Verified gateway pairs',i+100);
  }
  assert.deepEqual(counts,{main:5000,backup:5000,metadata:5000});
  const matrix={...counts};
  const controls=[];
  for(const name of ['corrupt','mime','oversize','redirect','delay','both','badJSON','wrongRoot','restored']){
    mode=name;
    const before={...counts};
    const observed=await page.evaluate(async ([mode,row])=>{
      try{
        if(mode==='badJSON')await window.metadata(row);
        else if(mode==='wrongRoot')await window.image(row,false,'unreviewed');
        else await window.image(row,mode!=='restored');
        return 'loaded';
      }catch(e){return e.message;}
    },[name,list[0]]);
    const expected={both:'V12 read refused: image digest',badJSON:'Digest',
      wrongRoot:'V12 read refused: unreviewed artwork root'}[name]??'loaded';
    assert.equal(observed,expected,name);
    assert.equal(counts.backup-before.backup,['wrongRoot','badJSON','restored'].includes(name)?0:1);
    controls.push([name,observed]);
  }
  assert.equal(unexpected,0);
  const result={root,renderer_sha256:sha(raw),manifest_sha256:sha(manifest),website:hashes,
    browser:browser.version(),matrix,controls,unique_images:names.size,evolution_pairs:4000,exited_pairs:1000,
    approved:false,public_requests:0,scope:'Loopback HTTP, pinned extracted directory. Reference JSON is an example. Live delivery and marketplace refresh untested.'};
  writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  console.log('Verified controls',controls.length);
} finally{
  if(browser)await browser.close();
  server.close();
  server.closeAllConnections();
}
