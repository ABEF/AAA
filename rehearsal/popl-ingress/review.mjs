// Actual unsigned modules. Controlled distinct reader and preview identities.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const [root,prior]=process.argv.slice(2);
const digest=x=>createHash('sha256').update(x).digest('hex');
const manifest=readFileSync(resolve(root,'release/popl.json'));
assert.equal(digest(manifest),'e7095a922d1aa29582e4f4dfcc35ceb51a69aa30e3c0dd6e40f93f03e1b83be6');
const web=name=>resolve(root,'web/v12',name);
for(const [file,pin] of Object.entries(JSON.parse(manifest).website_sha256))
  assert.equal(digest(readFileSync(web(file))),pin);
const load=name=>import(pathToFileURL(web(name+'.js')));
const {review,preparationPin}=await load('prepare');
const {selection,checkPlan}=await load('claims');
const {reviewedPosition}=await load('reader');
const {inventory}=await load('art');
const reader=digest('synthetic paired read configuration');
const split=projection=>({reader,projection});
const samples=JSON.parse(readFileSync(0,'utf8'));
const actions=[];
for(const {draft:d,body,identity,target,fees,projection,chain} of samples){
  const a=d.provenance, claim=body.action==='claim';
  const cfg={identity,target,fees};
  const r={preparation:split(projection),claim:cfg,entry:cfg,pool:body.pool_id,
           lossBps:300,fingerprint:d.contribution_policy?.fingerprint};
  const p={chain,owner:body.wallet,configuration:reader,confirmations:12,maxAgeSeconds:120,review:r};
  const s={owner:p.owner,block:a.block_number,hash:a.block_hash,timestamp:a.block_timestamp};
  const pay=d.claim_operations?.[0];
  const q={body,descriptor:claim?{address:pay.asset,decimals:pay.decimals,symbol:pay.symbol}:
            {address:body.source_asset},value:BigInt(claim?pay.view_raw:body.amount_in)};
  const check=(pins,draft=d)=>review(pins,s,q,draft,d.prepared_at);
  const title=check(p).title;
  actions.push(title);
  const common=structuredClone(p);
  delete common.review.preparation;
  assert.throws(()=>check(common),/config/);
  common.configuration=projection;
  assert.equal(check(common).title,title);
  const wrong=structuredClone(d);
  wrong.provenance[claim?'configuration_sha256':'deployment_configuration_sha256']=reader;
  assert.throws(()=>check(p,wrong),/config/);
  for(const pair of [null,{},reader,{reader,projection:reader},{reader,projection:'0'.repeat(64)},
      {reader,projection:[projection]},{reader,projection,extra:1},{reader:projection,projection:reader}]){
    assert.throws(()=>preparationPin({...p,review:{...r,preparation:pair}}),/configuration/);
  }
}
assert.equal(actions.length,5);
// Keep the actual plan, raw amounts and calldata untouched. Change only
// the simulated read provenance to model a separate fast read listener.
const raw=readFileSync(prior);
assert.equal(digest(raw),'4b56f4365c541f607cb7157c9c962f32156b18b3465a603bcf1b68ee303dfc1f');
const {p,items,ids,plan,prices,options}=JSON.parse(raw);
p.review.preparation=split(p.configuration);
p.configuration=reader;
p.maxAgeSeconds=120;
p.artwork=inventory(p);
p.lpAssets=p.assets.slice(0,2).map(x=>x.address);
p.royaltyAssets=p.assets.filter(x=>x.symbol!=='ZZZ').map(x=>x.address);
const a=items[0].provenance;
const s={owner:p.owner,ids,offset:0,mintedCount:1000,block:a.block_number,hash:a.block_hash,
  timestamp:a.block_timestamp,lifecycle:items[0].lifecycle,
  deployment:{deployment_block:a.deployment_block,deployment_block_hash:a.deployment_block_hash},
  quotes:new Map(Object.entries(prices).map(([k,v])=>[k,BigInt(v)*10n**18n]))};
assert.throws(()=>reviewedPosition(p,s,ids[0],items[0]));
for(const row of items)row.provenance.configuration_sha256=reader;
s.cards=items.map((row,i)=>reviewedPosition(p,s,ids[i],row));
const none=()=>assert.fail('Unplanned read');
const signal=new AbortController().signal;
const group=await selection(p,s,none,signal,undefined,options);
const run=response=>checkPlan(p,s,group,response,none,signal,()=>plan.prepared_at);
const out=await run(plan);
assert.equal(out.accepted.length,plan.next_batch.claim_operations.length);
assert.ok(out.accepted.length>0);
for(const nested of [false,true]){
  const altered=structuredClone(plan);
  (nested?altered.next_batch:altered).provenance.configuration_sha256=reader;
  await assert.rejects(run(altered),/identity|config/);
}
console.log(JSON.stringify({actions,accepted:out.accepted.length,paired_plan:true,wrong_reader_rejected:true,
  wrong_plan_and_nested_draft_rejected:true}));
