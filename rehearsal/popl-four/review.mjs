// Feed real NFT and summary reads plus modeled history envelopes to the release reader.
// This is an offline wire composition, not an indexer, receipt archive or hosted site.
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const [bundle,dir,out,...labels]=process.argv.slice(2);
const web=resolve(bundle,'web/v12');
const load=path=>JSON.parse(readFileSync(path,'utf8'));
const sha=x=>createHash('sha256').update(x).digest('hex');
const digest=xs=>sha(xs.join(','));
const release=load(join(bundle,'release/popl.json'));
for(const [file,hash] of Object.entries(release.website_sha256))
  assert.equal(sha(readFileSync(join(web,file))),hash);
const {V12Reader,ZERO}=await import(pathToFileURL(join(web,'reader.js')));
const {inventory}=await import(pathToFileURL(join(web,'art.js')));
const result={source:release.website_sha256['reader.js'],stages:{},controls:{}};
let artwork;
async function review(label){
  const filename='private-'+label+'.json',source=join(dir,'views1',filename);
  const {p,items}=load(source), totals=load(join(dir,'totals1',filename));
  const income=load(join(dir,'history',filename));
  assert.equal(income.input,sha(readFileSync(source)));
  const {provenance:a,lifecycle}=items[0], ids=items.map(x=>x.token_id);
  const {block_number:b,block_hash:h,block_timestamp:t}=a;
  assert.equal(totals.anchor,h);
  assert.equal(totals.configuration,p.configuration);
  assert.deepEqual(totals.token_ids,ids);
  const sum=f=>items.reduce((x,r)=>x+f(r),0n);
  const native=sum(r=>['lp','royalties'].reduce((z,k)=>z+BigInt(r.claimable[k].find(i=>i.asset===ZERO).raw),0n));
  const lp=items.every(r=>r.position.current_lp_value.available)?
      sum(r=>BigInt(r.position.current_lp_value.raw)).toString():null;
  assert.deepEqual(totals.summary,{claimable_eth_wei:native.toString(),lp_usd_18:lp});
  if(!artwork)artwork=inventory(p);
  p.artwork=artwork;
  p.checkpoint=income.input; // synthetic provenance only
  const head={chain_id:p.chain,provenance:a,lifecycle};
  const identity={available:true,through_block:b,block_hash:h,minted_count:1000,from_block:a.deployment_block,
    start_block_hash:a.deployment_block_hash,start_parent_hash:'0x'+'0'.repeat(64),
    checkpoint:{sha256:p.checkpoint,block_number:b,block_hash:h}};
  const history={...identity,indexer_next_block:b+1};
  const inv={schema:1,nft_contract:p.nft,wallet:p.owner,count:ids.length,token_ids:ids,available:true,
    inventory_sha256:digest(ids)};
  const addresses=p.assets.map(r=>r.address);
  const cursors={...inv,asset_count:3,asset_ids:addresses,asset_inventory_sha256:digest(addresses),
    asset_offset:0,asset_chunk_size:4,selected_asset_ids:addresses,next_asset_offset:null};
  const earned=(e,scope)=>({...e,...head,schema:1,scope,
    provenance:{...a,epochs:[{controller:p.access,activation_cutoff:null,history:identity}]}});
  const summary='/v1/wallets/'+p.owner+'/summary-all/'+b;
  const aggregate='/v1/wallets/'+p.owner+'/aggregate/'+b+'/0';
  const paths={'/v1/protocol':{...head,contracts:items[0].contracts,schema:2,
    wallet_view_profile:2,fixed_block_nft_view_profile:1,complete_wallet_summary_profile:1,
    minting:{channel:'opensea',direct_transaction_preparation_supported:false,available:null,stage_eligibility:'unverified'}},
    [summary]:{...head,...inv,history,complete:true,verified_count:ids.length,kind:'fixed_block_complete_wallet_summary',
      summary:totals.summary},
    [aggregate]:{...head,...cursors,history,complete:true,verified_count:ids.length,earnings_error:null,
      kind:'fixed_block_wallet_earnings_page',earnings:{...earned(income.wallet,'wallet'),...cursors}}};
  const cardPath=(id,e=false)=>'/v1/nfts/'+id+(e?'/earnings':'')+'/at/'+b+'/'+h;
  for(const item of items) {
    const id=item.token_id;
    paths[cardPath(id)]=item;
    paths[cardPath(id,true)]={...earned(income.cards[id],'nft'),owner:p.owner,token_id:id};
  }
  if(out==='--render'){
    const {render}=await import('./render.cjs');
    const {artwork:unused,owner,...pins}=p;
    return render(bundle,paths,{...pins,review:{}},owner,t,items);
  }
  let now=t*1000;
  const create=(table)=>new V12Reader(async path=>{
    assert(Object.hasOwn(table,path),'unknown wire route');
    return structuredClone(table[path]);
  },()=>now);
  const reader=create(paths);
  const cards=[];
  let wallet;
  for(let offset=0;offset<ids.length;offset+=8){
    wallet=await reader.load(p,offset);
    assert.equal(wallet.native,native);
    assert.equal(wallet.lp,lp===null?null:BigInt(lp));
    cards.push(...wallet.cards);
  }
  assert.deepEqual(cards.map(x=>x.id),ids);
  for(const [i,c] of cards.entries()){
    const item=items[i],r=item.principal_return;
    assert.equal(c.paid,r.paid);
    assert.equal(c.allocated,r.allocated);
    assert.equal(c.stage,item.position.evolution);
    assert.equal(c.status,item.position.status);
    for(const category of ['lp','royalties'])
      for(const row of c.balances[category])
        assert.equal(row.amount,BigInt(item.claimable[category].find(x=>x.asset===row.asset).raw));
    for(const row of c.principal)assert.equal(row.amount,r.allocated?
      BigInt(r.assets.find(y=>y.asset===row.asset).allocated_raw):null);
  }
  for(const key of ['day','all'])for(const x of wallet.earned[key]){
    for(const field of ['individual','collective','royalties']){
      const total=cards.reduce((u,c)=>u+c.earned[key].find(y=>y.asset===x.asset)[field],0n);
      assert.equal(total,x[field]);
    }
    if(x.asset===p.royaltyAssets[1])assert.equal(x.price,null);
  }
  result.stages[label]={count:ids.length,pages:Math.ceil(ids.length/8),phase:lifecycle.lp_exit_phase,
    active:cards.filter(c=>c.status==='active').length,exited:cards.filter(c=>c.status==='exited').length,
    dormant:cards.filter(c=>!c.activated).length,paid:cards.filter(c=>c.paid).length,
    positiveUnpaid:cards.filter(c=>!c.paid&&c.principal.some(v=>v.amount>0n)).length,
    unpricedRights:cards.filter(c=>c.earned.all.some(r=>r.royalties>0n&&r.price===null)).length,
    lpUsd18:lp,nativeRewardWei:native.toString(),events:income.wallet.event_count};
  if(label==='claimed'){
    const c=cards.find(c=>c.ordinal===700);
    assert(c.paid && c.activated && c.stage==='lp_exited');
    assert(c.balances.lp.concat(c.balances.royalties).every(r=>r.amount===0n));
    assert(c.earned.day.some(x=>x.royalties>0n)&&c.earned.all.some(x=>x.lp>0n));
  }
  async function check(name,edit){
    const table=structuredClone(paths);
    edit(table);
    const test=create(table);
    try{await test.load(p);}catch(e){
      assert.match(e.message,/^V12 read refused:/);
      assert.equal(test.current,undefined);
      result.controls[name]=e.message;
      return;
    }
    result.controls[name]='ACCEPTED';
  }
  if(label==='live'){
    await check('summaryLP',x=>{x[summary].summary.lp_usd_18=(BigInt(lp)+1n).toString();});
    await check('summaryETH',x=>{x[summary].summary.claimable_eth_wei=(native+1n).toString();});
    await check('earnings',x=>{
      const r=x[aggregate].earnings.all_time.find(z=>z.asset===p.royaltyAssets[1]);
      r.royalties_raw=(1n+BigInt(r.royalties_raw)).toString();
    });
    await check('stale',x=>{const r=x[cardPath(ids[0])];
      r.provenance={...r.provenance,block_hash:'0x'+'8'.repeat(64)};});
    const unavailable=structuredClone(paths);
    unavailable[summary].summary.claimable_eth_wei=null;
    unavailable[aggregate].earnings=null;
    Object.assign(unavailable[aggregate],{complete:false,verified_count:0,earnings_error:'earnings_unavailable'});
    const partial=await create(unavailable).load(p);
    assert.equal(partial.native,null);
    assert.equal(partial.earned,null);
    assert.equal(partial.lp,BigInt(lp));
    assert.deepEqual(partial.cards,cards);
  }
  if(label==='closing'){
    const id=cards.find(c=>c.stage==='lp_exited').id;
    await check('zeroShares',x=>{const r=x[cardPath(id)].position;
      r.shares_raw='0';r.local_custody.share_numerator_raw='0';});
    await check('owner',x=>{x[cardPath(id)].owner=ZERO;});
  }
  if(label==='through1000'){
    const id=cards.find(c=>c.activated).id;
    await check('paidWithBalance',x=>{x[cardPath(id)].principal_return.paid=true;});
  }
  if(label==='claimed'){
    await check('partialETH',x=>{x[summary].summary.claimable_eth_wei='0';});
    await check('partialDay',x=>{
      const r=x[aggregate].earnings.last_24h.find(z=>z.asset===p.royaltyAssets[1]);
      r.royalties_raw='1';
    });
  }
  now+=120000;
  assert.equal(reader.current,undefined);
  console.log(label,ids.length);
}
if(out==='--render'){
  const file=labels.shift();
  for(const label of labels)result.stages[label]=await review(label);
  writeFileSync(file,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
}else{
  for(const label of labels)await review(label);
  writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  console.log(result.controls);
  if(Object.values(result.controls).includes('ACCEPTED'))process.exitCode=2;
}
