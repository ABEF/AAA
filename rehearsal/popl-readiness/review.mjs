// Run the actual unsigned website functions. No provider, DOM or wallet.
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
const base=pathToFileURL(resolve(process.argv[2],'web/v12')).href+'/';
const {reviewedPosition}=await import(base+'reader.js');
const {imageName,inventory}=await import(base+'art.js');
const {intent,confirmedReview}=await import(base+'prepare.js');
const {p,item,id,asset,decimal,draft}=JSON.parse(readFileSync(0,'utf8'));
const a=item.provenance;
p.artwork=inventory(p);
p.lpAssets=p.assets.slice(0,2).map(x=>x.address);
p.royaltyAssets=p.assets.filter(x=>x.symbol!=='ZZZ').map(x=>x.address);
const s={owner:p.owner,ids:[id],offset:0,mintedCount:1000,block:a.block_number,
  hash:a.block_hash,timestamp:a.block_timestamp,lifecycle:item.lifecycle,
  deployment:{deployment_block:a.deployment_block,deployment_block_hash:a.deployment_block_hash}};
const card=reviewedPosition(p,s,id,item);
s.cards=[card];
const out={stage:card.stage,image:imageName(card),shares:String(card.shares),value:String(card.value)};
if(asset){
  const q=intent(p,s,card,asset,'contribute',decimal);
  out.body=q.body;
  if(draft){
    const check=d=>confirmedReview(p,s,card,q,d,()=>{throw Error('Unexpected follow-up read')},
                                   new AbortController().signal,()=>s.timestamp);
    await check(draft);
    const bad=structuredClone(draft);
    bad.transaction.value='0x'+(BigInt(bad.transaction.value)+1n).toString(16);
    await check(bad).then(()=>{throw Error('Extra wei accepted')},()=>{});
    bad.transaction.value=draft.transaction.value;
    const data=bad.transaction.data;
    bad.transaction.data=data.slice(0,-1)+(data.endsWith('0')?'1':'0');
    await check(bad).then(()=>{throw Error('Changed calldata accepted')},()=>{});
  }
}
process.stdout.write(JSON.stringify(out));
