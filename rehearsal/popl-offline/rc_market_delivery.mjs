// Read-only evidence. A local metadata mirror serves decoded captured bytes.
// No request is made to an IPFS host, marketplace, live wallet or chain.
// A fixture image URI is never rewritten or accepted as the reviewed URI.
import {strict as assert} from 'node:assert';
import {createHash} from 'node:crypto';
import {createReadStream, lstatSync, mkdirSync, readFileSync, realpathSync, writeFileSync} from 'node:fs';
import {createServer} from 'node:http';
import {createRequire} from 'node:module';
import {basename, dirname, join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';

const self=fileURLToPath(import.meta.url), root=resolve(dirname(self),'../..');
const lab=join(root,'cache-popl-release-pub16/vault-rc1');
const roles={
  continuity:'22dfd0c0b5efebeee61e0df5a1aee89759e07c22187ae6a25e06feffd8f2c3b2',
  carEvidence:'fcd205e443869eb4a94670b72a5f2602d5af40427e187d135e93efbcb1a204d1',
  lock:'b7528437990780150636fde1693487ae95503aa8443f284b0a2ee1b770d26ed0',
  indexedReader:'039cb0bc8ba968ea31a93b4104d28ec002f01154bbd050ae2c66cd018d38e66c',
  exporter:'6a87bea81441070abb30914c8ac18edbe16960b8354e858c14aa486e44e94115',
  node:'c0b01496cf3da5cceca86eb6e1b2ef5d088cd46ad4e97cf502e2c937fa7f56b9',
  playwright:'4e98f65f0a9d9bcab8cffc0c5cfdd87fd3f5b0be74fc494ff166a466b204cd44',
  browser:'41436563cbf1efa45c408bd5c0abea94b36f32220ac98521426ad190001a0e3c'
};
const web={
  'art.js':'7e38d139084a6ab05af7b9f58925369e795dd0e21436530e02c8807ce64872b5',
  'catalog.js':'d17c7edd089a270af76b7a4fb1b455b65f2b52239b95cdada6c4d0551621967e',
  'reader.js':'65a1480cc28ea6ceb2940f426c0a78c8cd1ceeba7dc125d8ead1f50afcd63e2d',
  'transport.js':'fa05eb56e65d9dd4cbd37347bfb2c5ea8f0c8fd69c6f4fd07d1688ead9fd4cfb',
  'keccak.js':'9ce5adfab857ebd229c6c5d5db2adb9fc44a28c938d73ee22419cf6cf64424b9'
};
const sha=data=>createHash('sha256').update(data).digest('hex');
const MIB=1<<20;
function pinned(file,digest,limit=8*MIB) {
  const stat=lstatSync(file);
  assert(stat.isFile() && stat.size>0 && stat.size<=limit);
  const bytes=readFileSync(file);
  assert.equal(bytes.length,stat.size);
  assert.equal(sha(bytes),digest);
  return bytes;
}
async function large(file,digest,limit) {
  const stat=lstatSync(file);
  assert(stat.isFile() && stat.size>0 && stat.size<=limit);
  const hash=createHash('sha256');
  let size=0;
  for await (const part of createReadStream(file)) {
    size+=part.length;
    assert(size<=stat.size);
    hash.update(part);
  }
  assert.equal(size,stat.size);
  assert.equal(hash.digest('hex'),digest);
}
function observed(log,meta,order,cid) {
  const roots=Array.from(log.matchAll(/^  root: (\S+)$/gm));
  assert.equal(roots.length,1);
  const prefix=roots[0][1], reviewed='ipfs://'+cid+'/';
  assert.equal(sha(prefix),meta.root_sha256);
  assert(prefix.startsWith('ipfs://') && prefix.endsWith('/') && prefix!==reviewed);
  const sections=log.split(/^  parked: ([01])$/m);
  assert.equal(sections.length,5);
  assert(sections[1]==='1' && sections[3]==='0');
  const stages=[],names=new Set(),ids=new Set();
  for(const [phase,section] of [sections[2],sections[4]].entries()) {
    const rows=[];
    for(const entry of section.matchAll(/^  ordinal: (.+)$/gm)) {
      const [index,token,weight,mark,gas,uri,...rest]=entry[1].split(' ');
      const ordinal=rows.length+1, activated=ordinal!==1000;
      const [expectedIndex,rarity,trait,base]=order[ordinal-1].split(',');
      assert(index===String(ordinal) && index===expectedIndex && !rest.length && +gas>0);
      assert.equal(weight,activated?trait:'0');
      assert(uri.startsWith('data:application/json;base64,'));
      const encoded=uri.slice(uri.indexOf(',')+1);
      const data=Buffer.from(encoded,'base64');
      assert.equal(data.toString('base64'),encoded);
      const m=JSON.parse(data);
      const attrs=Object.fromEntries(m.attributes.map(x=>[x.trait_type,x.value]));
      assert.equal(Object.keys(attrs).length,m.attributes.length);
      const missing=activated && !phase;
      const stage=activated?'activated':'dormant';
      const name=base+'-'+stage+'.svg';
      assert(/^[a-z-]+\.svg$/.test(name) && m.image===prefix+name && m.image!==reviewed+name);
      assert.equal(m.name,'PoPL #'+token);
      assert.equal(attrs.Rarity,rarity);
      assert.equal(attrs['NFT-sale royalty weight'],Number(trait));
      assert.equal(attrs.Lifecycle,!activated?'Awaiting activation':missing?'LP parked':'Operating');
      assert.equal(attrs.Evolution,!activated?'Dormant':missing?'Valuation unavailable':'Activated');
      assert.equal(m.royalty_activated,activated);
      assert.equal(m.valuation_available,!missing);
      assert.equal(m.lp_value_usd_18,missing?null:mark);
      assert.equal(BigInt(mark)>0n,activated && !missing);
      assert(m.lp_exited===false && m.principal_paid===false);
      const row={ordinal,stage,name,token,data,digest:sha(data),block:m.metadata_snapshot_block,
                 timestamp:m.metadata_snapshot_timestamp};
      if(phase) {
        const previous=stages[0][ordinal-1];
        assert.equal(previous.token,token);
        assert.equal(previous.name,name);
        assert.equal(previous.block,row.block);
        assert.equal(previous.timestamp,row.timestamp);
        assert.equal(previous.digest!==row.digest,activated);
      }
      names.add(name);
      ids.add(token);
      rows.push(row);
    }
    assert.equal(rows.length,1000);
    stages.push(rows);
  }
  assert.equal(ids.size,1000);
  assert.equal(names.size,543);
  return {names,stages,fixture:prefix.slice(7,-1)};
}
async function imagesFromCar(file,site,proof,names) {
  await large(file,proof.car_sha256,proof.car_bytes);
  const source=join(root,'rehearsal/v12-delivery');
  pinned(join(source,'package-lock.json'),roles.lock);
  async function dependency(name,digest) {
    const path=join(source,'node_modules',name);
    pinned(path,digest);
    return import(pathToFileURL(path).href);
  }
  const {CarIndexedReader}=await dependency('@ipld/car/src/indexed-reader.js',roles.indexedReader);
  const {exporter}=await dependency('ipfs-unixfs-exporter/dist/src/index.js',roles.exporter);
  const car=await CarIndexedReader.fromFile(file);
  const seen=new Set(),nodes=new Map(),assets=new Map();
  const blockstore={async *get(cid) {
    const id=cid.toString();
    if(nodes.has(id)) {yield nodes.get(id); return;}
    const {bytes}=await car.get(cid);
    assert(bytes.length<=2*MIB && cid.multihash.code===18);
    assert.equal(sha(bytes),Buffer.from(cid.multihash.digest).toString('hex'));
    seen.add(id);
    if(cid.code===112 && nodes.size<512)nodes.set(id,bytes);
    yield bytes;
  }};
  async function read(name,digest) {
    const entry=await exporter(proof.cid+'/'+name,blockstore);
    assert(['raw','file'].includes(entry.type) && entry.size<=BigInt(MIB));
    const pieces=[];
    let size=0;
    for await(const part of entry.content()) {
      size+=part.length;
      assert(size<=MIB);
      pieces.push(part);
    }
    const bytes=Buffer.concat(pieces);
    assert.equal(BigInt(bytes.length),entry.size);
    assert.equal(sha(bytes),digest);
    return bytes;
  }
  try {
    assert.deepEqual((await car.getRoots()).map(x=>x.toString()),[proof.cid]);
    const manifest=JSON.parse(await read('SHA256-manifest.json',proof.manifest_sha256));
    for(const name of names) {
      const pin=manifest.files[name];
      const bytes=await read(name,pin.sha256);
      const original=pinned(join(site,'assets/nfts',name),pin.sha256,MIB);
      assert(bytes.equals(original) && bytes.length===pin.bytes);
      assets.set(name,{bytes,original,hash:pin.sha256});
    }
  } finally {await car.close();}
  return {assets,blocks:seen.size};
}

// browserSide defines the rehearsal's metadata comparison. The website's
// original picture, transport, digest checks and native decoder do the rest.
async function browserSide(cid) {
  const {picture,imageName,ARTWORK_CID}=await import('/v12/art.js');
  const {bytes,decode}=await import('/v12/transport.js');
  if(cid!==ARTWORK_CID)throw Error('artwork root');
  const digest=async data=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),
      b=>b.toString(16).padStart(2,'0')).join('');
  window.observe=async row=>{
    const data=await bytes('/metadata/'+row.ordinal+'.json',new AbortController().signal,8192);
    if(await digest(data)!==row.digest)throw Error('observation mismatch');
    const json=decode(new TextDecoder('utf-8',{fatal:true}).decode(data));
    if(json.name!=='PoPL #'+row.token || imageName(row)!==row.name ||
       !json.image.endsWith('/'+row.name))throw Error('observation identity');
  };
  window.image=async(row,root=cid)=>{
    const {blob,backup}=await picture(row,new AbortController().signal,root);
    if(blob.type!=='image/svg+xml' || await digest(await blob.arrayBuffer())!==row.hash)
      throw Error('different image bytes');
    const url=URL.createObjectURL(blob);
    try {
      const img=new Image();
      img.src=url;
      await img.decode();
      if(!(img.naturalWidth && img.naturalHeight))throw Error('no dimensions');
    } finally {URL.revokeObjectURL(url);}
    return backup;
  };
}
async function inspect(store,state,site,proof,driver,browserPath) {
  const modules=new Map(Object.entries(web).map(([name,digest])=>
    ['/v12/'+name,pinned(join(site,'v12',name),digest)]));
  const counts={metadata:0,primary:0,mirror:0,unexpected:0};
  const prefix='/ipfs/'+proof.cid+'/';
  let mode='parked',phase=0;
  const server=createServer((req,res)=>{
    const send=(status,mime,body)=>{res.writeHead(status,{'Content-Type':mime,'Cache-Control':'no-store',
      'Content-Length':body.length});res.end(body);};
    const reject=()=>{counts.unexpected++;send(404,'text/plain','');};
    const url=req.url;
    if(req.method!=='GET'||req.headers.host!=='127.0.0.1:'+server.address().port)return reject();
    if(url==='/')return send(200,'text/html','<link rel="icon" href="data:,">');
    if(modules.has(url))return send(200,'text/javascript',modules.get(url));
    const key=/^\/metadata\/([1-9]\d{0,3})\.json$/.exec(url);
    if(key && +key[1]<=1000) {
      counts.metadata++;
      const index=Number(key[1])-1;
      const data=state.stages[mode==='stale'?0:phase][index].data;
      if(mode==='missing')return send(503,'text/plain','');
      if(mode==='other-token')return send(200,'application/json',state.stages[phase][index+1].data);
      if(mode==='partial-meta')return send(200,'application/json',data.subarray(0,data.length-1));
      return send(200,'application/json',data);
    }
    const primary=url.startsWith('/assets/nfts/');
    const name=primary?url.slice(13):url.startsWith(prefix)?url.slice(prefix.length):'';
    const entry=store.get(name);
    if(!entry)return reject();
    counts[primary?'primary':'mirror']++;
    const bytes=primary?entry.original:entry.bytes;
    if((primary && mode==='parked') || mode==='outage')return send(503,'text/plain','');
    if((primary && mode==='partial-cache') || mode==='both-partial')
      return send(200,'image/svg+xml',bytes.subarray(0,bytes.length-1));
    if((primary && mode==='wrong-cache') || mode==='both-wrong')
      return send(200,'image/svg+xml',store.get(state.stages[0][999].name).bytes);
    if(phase===1 && primary && mode==='range-cache')return send(206,'image/svg+xml',bytes);
    return send(200,'image/svg+xml',bytes);
  });
  const {chromium}=createRequire(import.meta.url)(driver);
  await new Promise((ok,no)=>server.once('error',no).listen(0,'127.0.0.1',ok));
  let browser;
  try {
    browser=await chromium.launch({executablePath:browserPath,headless:true,
      args:['--disable-background-networking','--no-proxy-server',
            '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
    const origin='http://127.0.0.1:'+server.address().port;
    const page=await browser.newPage({serviceWorkers:'block'});
    await page.route('**/*',route=>{
      if(new URL(route.request().url()).origin===origin)return route.continue();
      counts.unexpected++;
      return route.abort();
    });
    await page.goto(origin+'/');
    await page.evaluate(browserSide,proof.cid);
    const pack=({ordinal,stage,name,token,digest})=>
      ({ordinal,stage,name,token,digest,hash:store.get(name).hash});
    const controls=[];
    async function check(name,action,expect,requests) {
      mode=name;
      const before={...counts};
      const response=await page.evaluate(async({action,row,fixture})=>{
        try {
          if(action==='meta'){await window.observe(row);return 'matched';}
          return await window.image(row,action==='fixture'?fixture:undefined)?'mirror':'primary';
        } catch(e) {return e.message;}
      },{action,row:pack(state.stages[phase][0]),fixture:state.fixture});
      assert.equal(response,expect,name);
      assert.deepEqual(['metadata','primary','mirror'].map(key=>counts[key]-before[key]),requests);
      controls.push([name,response]);
    }
    await check('fixture-root','fixture','V12 read refused: unreviewed artwork root',[0,0,0]);
    for(phase=0;phase<=1;phase++){
      mode=phase?'resumed':'parked';
      const rows=state.stages[phase].map(pack);
      const distinct=Array.from(new Map(rows.map(row=>[row.name,row])).values());
      assert.equal(distinct.length,store.size);
      for(const [command,data] of [['metadata',rows],['images',distinct]]) {
        for(let i=0;i<data.length;i+=75) {
          await page.evaluate(async({chunk,command,mirror})=>{
            for(let j=0;j<chunk.length;j+=5)await Promise.all(chunk.slice(j,j+5).map(async row=>{
              if(command==='metadata')return window.observe(row);
              if(await window.image(row)!==mirror)throw Error('unexpected path');
            }));
          },{chunk:data.slice(i,i+75),command,mirror:phase===0});
        }
      }
      console.log('Verified',mode,rows.length,'metadata observations and',distinct.length,'distinct pictures.');
    }
    assert.deepEqual(counts,{metadata:2000,primary:1086,mirror:543,unexpected:0});
    const matrix={...counts};
    phase=1;
    for(const name of ['stale','other-token','partial-meta'])
      await check(name,'meta','observation mismatch',[1,0,0]);
    await check('missing','meta','V12 read refused: service response',[1,0,0]);
    await check('recovered-meta','meta','matched',[1,0,0]);
    for(const name of ['wrong-cache','partial-cache','range-cache'])
      await check(name,'picture','mirror',[0,1,1]);
    for(const name of ['both-partial','both-wrong'])
      await check(name,'picture','V12 read refused: image digest',[0,1,1]);
    await check('outage','picture','V12 read refused: service response',[0,1,1]);
    await check('healthy','picture','primary',[0,1,0]);
    assert.equal(counts.unexpected,0);
    return {matrix,controls,totals:counts,browser:browser.version()};
  } finally {
    try {await browser?.close();}
    finally {server.closeAllConnections();await new Promise(ok=>server.close(ok));}
  }
}

let step='bounded inputs';
async function run(){
  const {values}=parseArgs({options:Object.fromEntries(['output','browser','driver','car','site','capture']
                         .map(key=>[key,{type:'string'}]))});
  const out=resolve(values.output);
  assert.equal(dirname(out),realpathSync(lab));
  assert(/^delivery42[a-z0-9-]+$/.test(basename(out)));
  mkdirSync(out,{mode:0o700});
  const node=realpathSync(process.execPath), browser=realpathSync(values.browser);
  const driver=realpathSync(values.driver), site=realpathSync(values.site);
  const car=realpathSync(values.car), log=realpathSync(values.capture);
  // All browser profiles and helper scratch files are isolated here.
  process.env.TEMP=process.env.TMP=process.env.TMPDIR=out;
  await large(node,roles.node,256*MIB);
  await large(browser,roles.browser,512*MIB);
  pinned(driver,roles.playwright);
  const evidence=join(root,'evidence');
  const previous=JSON.parse(pinned(join(evidence,'popl-offline-20261231/VAULT_RC_SERVICE_CONTINUITY.json'),
                                  roles.continuity));
  const proof=JSON.parse(pinned(join(evidence,'v12-delivery-20261216/CAR.json'),roles.carEvidence));
  const meta=previous.records.metadata;
  assert.equal(proof.artwork_order_hash,'0x'+meta.order_hash);
  const order=pinned(join(evidence,'v12-sale-content-20261213/ORDER.csv'),meta.order_csv)
        .toString().trim().split(/\r?\n/).slice(1);
  assert.equal(order.length,1000);
  step='captured stages';
  const state=observed(pinned(log,meta.capture).toString(),meta,order,proof.cid);
  step='CAR and website';
  const {assets,blocks}=await imagesFromCar(car,site,proof,state.names);
  console.log('Verified the distinct fixture base and reviewed CAR,',assets.size,'matching files.');
  step='isolated local browser';
  const observedDelivery=await inspect(assets,state,site,proof,driver,browser);
  step='reviewed output';
  const result={script:sha(readFileSync(self)),roles,web,
    assembly:previous.assembly,metadata_capture:meta.capture,order_csv:meta.order_csv,
    fixture_uri_sha256:meta.root_sha256,reviewed_uri_sha256:sha('ipfs://'+proof.cid+'/'),
    same_root:false,direct_uri_accepted:false,verified_website_suffixes:state.names.size,
    car_sha256:proof.car_sha256,manifest_sha256:proof.manifest_sha256,car_blocks_read:blocks,
    captured_rows:2000,metadata_changes:999,same_picture_pairs:1000,decoded_pictures:assets.size*2,
    ...observedDelivery,
    scope:'Loopback replay of the two historical RC1 metadata captures. Reviewed CAR and website artwork '
          +'matched by filename only after direct fixture root refusal. Stale metadata detected by the '
          +'rehearsal against independently pinned captured bytes. No live chain, external gateway, marketplace '
          +'or refresh timer evidence. Neither the fixture URI nor these checks qualify published content.',
    deployment:false,submitted_transactions:0,sealing:false,production_approved:false};
  writeFileSync(join(out,'result.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  console.log('Loopback checks passed.');
}
run().catch(error=>{
  const line=error.stack?.match(/rc_market_delivery\.mjs:(\d+)/)?.[1];
  const type=/^(E[A-Z_]+|ERR_[A-Z_]+)$/.test(error.code)?error.code:error.name;
  console.error('Stopped at',step,type,'line',line??'unknown');
  process.exitCode=1;
});
