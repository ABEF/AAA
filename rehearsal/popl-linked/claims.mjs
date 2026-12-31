// Current release modules, retained simulation responses and explicit synthetic anchor/quote changes.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const [release,prior,out]=process.argv.slice(2);
const sha=data=>createHash('sha256').update(data).digest('hex');
const manifest=readFileSync(join(release,'release/popl.json'));
assert.equal(sha(manifest),'57c07b96869d320b000088e85c5bd31a576a24ecb45649a2db1fd472f9fdca4c');
const web=resolve(release,'web/v12');
for(const [name,pin] of Object.entries(JSON.parse(manifest).website_sha256))
  assert.equal(sha(readFileSync(join(web,name))),pin);
const load=name=>import(pathToFileURL(join(web,name+'.js')));
const {selection,checkPlan,estimate}=await load('claims');
const {reviewedPosition,ZERO}=await load('reader');
const {inventory}=await load('art');
const hashes=[
'20d8c500a9629989d42b630ca2afebab30b24c5c61056ea376ea7f786f395776',
'f45dc53f37388a755714d71b1707b8e8c2372601a0d8c57dc0e0089398fc4511',
'4b56f4365c541f607cb7157c9c962f32156b18b3465a603bcf1b68ee303dfc1f',
'8319d77776e4a0d8f9529c0abb972118e36f6ffda022d60e655f164d9ee07da2',
'a7e20c00e0e1a5b375732afe4185b6eecc6779b11c48c5b7834a708023df21de',
'79219069b6626c1fcda4b60fc268e9507e41f007479bd2dd7b7d8a2b0d5ad1c8'];
const input=hashes.map((pin,i)=>{
  const raw=readFileSync(join(prior,'join'+(i<2?5:6),'private-batch'+(i<2?i:i-2)+'.json'));
  assert.equal(sha(raw),pin);
  return JSON.parse(raw);
});
const unit=10n**18n;
const key=({token_id,asset,royalty})=>[token_id,asset,+royalty].join('/');
const none=()=>assert.fail('Unplanned read');
const signal=new AbortController().signal;
const original=inventory(input[0].p);
function portfolio(q,early=0){
  const {items,ids}=q,p={...q.p,artwork:original};
  p.maxAgeSeconds=120;
  p.lpAssets=p.assets.slice(0,2).map(x=>x.address);
  p.royaltyAssets=p.assets.filter(x=>x.symbol!=='ZZZ').map(x=>x.address);
  const a=items[0].provenance;
  const s={owner:p.owner,ids,offset:0,mintedCount:1000,block:a.block_number-(early?1:0),
    hash:early?'0x'+sha('earlier fixture '+a.block_hash):a.block_hash,timestamp:a.block_timestamp-early,
    lifecycle:items[0].lifecycle,deployment:{deployment_block:a.deployment_block,deployment_block_hash:a.deployment_block_hash},
    quotes:new Map(Object.entries(q.prices).map(([k,v])=>[k,BigInt(v)*unit]))};
  const old=structuredClone(items);
  if(early)for(const item of old)Object.assign(item.provenance,{block_number:s.block,block_hash:s.hash,block_timestamp:s.timestamp});
  s.cards=old.map((row,i)=>reviewedPosition(p,s,ids[i],row));
  return {p,s,old};
}
function ledger(items){
  const entries=new Map();
  for(const item of items)for(const kind of ['lp','royalties'])for(const row of item.claimable[kind]){
    if(row.raw==='0')continue;
    const k=key({asset:row.asset,royalty:kind==='royalties',token_id:item.token_id});
    assert.ok(!entries.has(k)&&row.raw!==null);
    entries.set(k,BigInt(row.raw));
  }
  return entries;
}
const results=[],paid=new Set();
let owed=ledger(input[0].items);
const start=owed.size;
for(const [i,q] of input.entries()){
  assert.deepEqual(ledger(q.items),owed);
  const {s,p,old}=portfolio(q,2);
  const group=await selection(p,s,none,signal,undefined,q.options);
  const calls=new Set();
  const paths=new Map();
  for(const item of [...old,...q.items]){
    const a=item.provenance;
    paths.set('/v1/nfts/'+item.token_id+'/at/'+a.block_number+'/'+a.block_hash,item);
  }
  const clock=()=>q.plan.prepared_at;
  const read=async path=>{
    assert.ok(paths.has(path)&&!calls.has(path));
    calls.add(path);
    return paths.get(path);
  };
  const draft=await checkPlan(p,s,group,q.plan,read,signal,clock);
  assert.equal(calls.size,2*new Set(draft.accepted.map(x=>x.claim.token_id)).size);
  const quote=estimate(s,draft.accepted,draft.fee);
  if(i>=2)assert.equal(quote.net,null);
  for(const x of draft.accepted){
    const k=key(x.claim);
    assert.equal(owed.get(k),x.value);
    assert.ok(!paid.has(k)&&owed.delete(k));
    paid.add(k);
  }
  for(const x of draft.deferred)assert.equal(owed.get(key(x.claim)),x.value);
  results.push({selected:group.items.length,accepted:draft.accepted.length,excluded:draft.deferred.length,
                anchorReads:calls.size,remaining:owed.size});
  if(i!==0)continue;
  const last=draft.accepted.at(-1).claim;
  const first=draft.accepted[0].claim;
  assert.notEqual(last.token_id,first.token_id);
  const mutate=(id,change)=>async path=>{
    const row=structuredClone(paths.get(path));
    if(row.token_id===id&&row.provenance.block_number!==s.block)change(row);
    return row;
  };
  const verify=(r,ctrl=signal,time=clock)=>checkPlan(p,s,group,q.plan,r,ctrl,time);
  await assert.rejects(verify(mutate(last.token_id,r=>{r.owner=ZERO})),/NFT identity/);
  await assert.rejects(verify(mutate(first.token_id,r=>{r.claimable.lp.find(v=>v.asset===ZERO).raw='0'})),/claim balance changed/);
  await assert.rejects(verify(mutate(first.token_id,r=>{r.provenance.block_hash=s.hash})),/anchor identity/);
  const controller=new AbortController();
  await assert.rejects(verify(async path=>{controller.abort();return paths.get(path)},controller.signal),{name:'AbortError'});
  let current=clock();
  await assert.rejects(verify(async path=>{current=q.plan.expires_at;return paths.get(path)},signal,()=>current),/expired preview/);
  await assert.rejects(verify(none,signal,()=>q.plan.expires_at),/plan clock or anchor/);
}
assert.equal(owed.size,0);
assert.equal(paid.size,start);
const {p,s}=portfolio(input[0]);
for(const card of s.cards)for(const rows of Object.values(card.balances))for(const r of rows)r.amount=0n;
const [a,b]=s.cards;
const row=(c,k,asset)=>c.balances[k].find(r=>r.asset===asset);
const assets=p.assets.filter(d=>d.decimals===6).slice(0,3).map(d=>d.address);
const [token,other,missing]=assets;
s.quotes=new Map([[ZERO,unit],[token,unit],[other,unit]]);
row(a,'lp',ZERO).amount=35n*unit/100n;
row(b,'royalties',ZERO).amount=65n*unit/100n;
row(a,'royalties',token).amount=600000n;
row(b,'royalties',token).amount=399999n;
row(a,'royalties',other).amount=600000n;
row(b,'royalties',other).amount=null;
row(b,'royalties',missing).amount=5000000n;
const choose=async(options={})=>selection(p,s,none,signal,undefined,options);
const initial=await choose();
assert.equal(initial.items.length,2);
assert.ok(initial.items.every(x=>x.claim.asset===ZERO));
assert.deepEqual(initial.retained.map(x=>x.reason).sort(),['incomplete','small','unpriced']);
assert.equal(initial.unknown.length,1);
assert.equal(estimate(s,initial.items,1n).gross,unit);
const exact=await choose({small:true,unpriced:true});
assert.equal(exact.items.length,6);
assert.equal(exact.unknown.length,1);
assert.equal(estimate(s,exact.items,1n).gross,null);
assert.equal((await choose({unpriced:true})).items.length,3);
assert.equal((await choose({small:true})).items.length,5);
// A fresh display quote changes eligibility, never the number of token units owed.
const repriced={...s,quotes:new Map([[ZERO,unit-1n],[token,unit*2n],[other,unit]])};
const fresh=await selection(p,repriced,none,signal);
assert.deepEqual(fresh.items.map(x=>x.value),[600000n,399999n]);
const wide=portfolio(input[2]);
const part=await selection(wide.p,wide.s,none,signal,undefined,{unpriced:true});
assert.ok(part.next);
await assert.rejects(selection(wide.p,{...wide.s},none,signal,part.next,{unpriced:true}),/claim cursor/);
await assert.rejects(selection(wide.p,wide.s,none,signal,part.next,{}),/claim cursor/);
const tail=await selection(wide.p,wide.s,none,signal,part.next,{unpriced:true});
assert.equal(new Set([...part.items,...tail.items].map(x=>key(x.claim))).size,61);
const report={release:sha(manifest),originalInputs:hashes,entries:start,results,syntheticAnchors:true,
  amounts:'Exact units per NFT, asset and ledger across six retained planning responses. Final accepted amounts simulated only.',
  refusal:['new owner','changed amount','other hash','abort during reads','expiry during reads','expired plan','stale continuation','changed preferences'],
  optIns:{default:2,small:5,unpriced:3,both:6,unknown:1}};
writeFileSync(out,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log('Verified',paid.size,'distinct entries across',results.length,'plans');
