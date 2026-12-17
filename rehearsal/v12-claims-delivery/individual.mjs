// Isolate the shared per-card review after introducing multi-NFT claim verification.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
const [site,folder,drafts,out]=process.argv.slice(2);
const sha=x=>createHash('sha256').update(x).digest('hex');
const mod=name=>import(pathToFileURL(resolve(site,'v12',name+'.js')));
const {reviewedPosition}=await mod('reader');
const {intent,confirmedReview}=await mod('prepare');
const {selection}=await mod('claims');
const manifest=readFileSync(join(folder,'pins.json'));
assert.equal(sha(manifest),'ee1108b6281244c9e07b2a6c5feca02889531353b2ea313ed709d48ae42ce508');
const {pin,sha256}=JSON.parse(manifest);
const raw=readFileSync(join(folder,'private.json')),payload=readFileSync(drafts);
assert.equal(sha(raw),sha256);
assert.equal(sha(payload),'cd5e08dac49b77383c61768343b76a4250c99f17fcbea6df16a85e24113f95db');
const {responses,expected}=JSON.parse(raw);
const rows=JSON.parse(payload);
const d=rows[0].response,provenance=d.provenance;
const p={...pin,configuration:provenance.deployment_configuration_sha256,
  review:{pool:d.pool_id,fingerprint:d.contribution_policy.fingerprint,lossBps:d.execution_limit_bps,
    entry:{identity:provenance.activation_configuration_sha256,target:rows[0].entry,fees:rows[0].fees},
    claim:{identity:rows[3].response.provenance.transaction_configuration_sha256,target:rows[3].router,fees:rows[3].fees}}};
const template=responses['/v1/nfts/'+expected.ids[0]+'/at/99/'+provenance.block_hash];
const {deployment_block,deployment_block_hash}=template.provenance;
const s={owner:p.owner,ids:[d.token_id],lifecycle:template.lifecycle,block:98,hash:'0x'+sha('earlier'),
  timestamp:3998,mintedCount:1000,deployment:{deployment_block,deployment_block_hash},offset:0};
function item(id,active,b){
  const copy=structuredClone(template),info=p.artwork[id],pos=copy.position;
  Object.assign(copy,{token_id:id,mint_ordinal:info.ordinal,traits:info.traits});
  Object.assign(copy.provenance,{configuration_sha256:p.configuration,block_number:b,
    block_hash:b===98?s.hash:provenance.block_hash,block_timestamp:b===98?3998:4000});
  Object.assign(copy.royalty_reporting.opening,{mint_end:300,claims_open_at:3900,claims_open:true});
  Object.assign(pos,{evolution:active?'activated':'dormant',status:active?'active':'dormant',
    royalty_weight:active?['Commun','Rare','Legendary'].indexOf(info.traits.rarity)+1:0,activated:active});
  if(!active)Object.assign(pos,{shares_raw:'0',local_custody:null});
  pos.current_lp_value.raw=active?rows[2].response.current_attached_value.usd_18:'0';
  for(const [kind,i] of [['lp',3],['royalties',4]]){
    const op=rows[i].response.claim_operations[0];
    for(const entry of copy.claimable[kind])entry.raw=active&&op.asset===entry.asset?op.view_raw:'0';
  }
  return copy;
}
const checks=[];
const signal=new AbortController().signal;
for(const [i,row] of rows.entries()){
  const id=d.token_id,active=i>=2;
  const card=reviewedPosition(p,s,id,item(id,active,98));
  s.cards=[card];
  const op=row.request.claims?.[0];
  const q=intent(p,s,card,row.request.source_asset??op.asset,op?(op.royalty?'royalties':'lp'):'contribute',i===2?'5':'100');
  assert.deepEqual(q.body,row.request);
  const review=corrupt=>confirmedReview(p,s,card,q,row.response,async path=>{
    const fresh=path.endsWith(provenance.block_hash);
    const dto=item(id,active,fresh?99:98);
    if(fresh && corrupt)dto.owner='0x'+'0'.repeat(40);
    return dto;
  },signal,()=>4002);
  assert.equal((await review(false)).block,99);
  await assert.rejects(review(true),/NFT identity/);
  checks.push(row.name);
}
// A wallet starting on its last page wraps once. Stop on unknown off-page state.
s.ids=expected.ids;
s.offset=992;
s.cards=s.ids.slice(s.offset).map(id=>reviewedPosition(p,s,id,item(id,false,98)));
const visited=[],counts=[];
let cursor;
do{
  let extra=0;
  const part=await selection(p,s,async path=>{
    extra++;
    return item(path.split('/')[3],false,98);
  },signal,cursor);
  assert(extra<=8 && !part.items.length);
  visited.push(...part.cards.map(c=>c.id));
  counts.push(extra);
  cursor=part.next;
}while(cursor);
assert.deepEqual(visited,s.ids.slice(992).concat(s.ids.slice(0,992)));
await assert.rejects(selection(p,s,async()=>{throw Error('missing');},signal),/missing/);
writeFileSync(out,JSON.stringify({single_reviews:checks,transfer_refusals:checks.length,
  inventory:visited.length,extra_reads:counts.reduce((x,y)=>x+y),groups:counts.length,
  maximum_extra_reads:Math.max(...counts),missing_page_refused:true,submitted:0,
  scope:'Synthetic paused-free wallet. 1,000 dormant cards in separate bounded calls with no elapsed time claim.'},null,2)+'\n',{flag:'wx'});
console.log('Verified',checks,'and',visited.length,'IDs');
