// Run the actual RC1 claim-selection and draft-review modules with private projections.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const root=resolve(process.argv[2]);
const sha=b=>createHash('sha256').update(b).digest('hex');
const manifest=readFileSync(resolve(root,'release/popl.json'));
assert.equal(sha(manifest),'827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670');
const web=resolve(root,'web/v12');
for(const [f,h] of Object.entries(JSON.parse(manifest).website_sha256))
  assert.equal(sha(readFileSync(resolve(web,f))),h);
const load=name=>import(pathToFileURL(resolve(web,name+'.js')));
const {reviewedPosition}=await load('reader');
const {inventory}=await load('art');
const {selection,checkPlan,estimate}=await load('claims');
const {p,items,ids,quotes,plan,options,later}=JSON.parse(readFileSync(0,'utf8'));
const a=items[0].provenance;
p.artwork=inventory(p);
p.lpAssets=p.assets.slice(0,2).map(x=>x.address);
p.royaltyAssets=p.assets.filter(x=>x.symbol!=='ZZZ').map(x=>x.address);
const s={owner:p.owner,ids,offset:0,mintedCount:1000,block:a.block_number,
  hash:a.block_hash,timestamp:a.block_timestamp,lifecycle:items[0].lifecycle,
  deployment:{deployment_block:a.deployment_block,deployment_block_hash:a.deployment_block_hash},
  quotes:new Map(Object.entries(quotes).map(([k,v])=>[k,BigInt(v)]))};
s.cards=items.map((item,i)=>reviewedPosition(p,s,ids[i],item));
const signal=new AbortController().signal;
const chosen=await selection(p,s,()=>assert.fail('Unplanned read'),signal,undefined,options);
const answer={body:chosen.body,more:!!chosen.next,retained:chosen.retained.map(x=>x.reason),
  unknown:chosen.unknown.length};
if(plan){
  const paths=new Map();
  for(const item of [...items,...later]){
    const h=item.provenance;
    paths.set('/v1/nfts/'+item.token_id+'/at/'+h.block_number+'/'+h.block_hash,item);
  }
  const reads=new Set();
  const read=async path=>{
    assert.ok(paths.has(path)&&!reads.has(path));
    reads.add(path);
    return paths.get(path);
  };
  const draft=await checkPlan(p,s,chosen,plan,read,signal,()=>plan.prepared_at);
  answer.accepted=draft.accepted.map(x=>x.claim);
  answer.deferred=draft.deferred.map(x=>x.claim);
  answer.rechecked=reads.size;
  assert.equal(reads.size,(a.block_number===plan.provenance.block_number?0:2)*
    new Set(answer.accepted.map(x=>x.token_id)).size);
  if(answer.accepted.length)
    answer.unpriced=estimate(s,draft.accepted,draft.fee).gross===null;
}
console.log(JSON.stringify(answer));
