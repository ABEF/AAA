// Consume only fresh synthetic frames from the isolated RC1 wallet rehearsal.
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';

const [reader,pin]=process.argv.slice(2);
assert.equal(createHash('sha256').update(readFileSync(reader)).digest('hex'),pin);
const {V12Reader}=await import(pathToFileURL(reader));
const frames=JSON.parse(readFileSync(0,'utf-8'));
const records=[], refused=[];
let frame,elapsed=0;
const seen=new Set();
const consumer=new V12Reader(async path=>{
  assert.ok(Object.hasOwn(frame.paths,path)&&!seen.has(path),'Missing or duplicate path');
  seen.add(path);
  return structuredClone(frame.paths[path]);
},()=>1000*frame.stamp+elapsed,()=>elapsed);
for(frame of frames){
  seen.clear();
  const view=await consumer.load(frame.pins);
  const x=frame.expected;
  assert.equal(view.owner,x.owner);
  assert.equal(view.block,x.block);
  assert.equal(view.hash,x.hash);
  assert.equal(view.lp,BigInt(x.lp));
  assert.equal(view.native,BigInt(x.eth));
  assert.deepEqual(view.ids,x.cards.map(c=>c.id));
  assert.equal(seen.size,Object.keys(frame.paths).length);
  assert.equal(view.cards.length,x.cards.length);
  for(const [j,card] of view.cards.entries()){
    const item=x.cards[j];
    assert.equal(card.status,item.status);
    assert.equal(card.paid,item.paid);
    assert.equal(card.legs.length,item.status==='active'?2:0);
    assert.equal(card.principal[0].amount,item.principal===null?null:BigInt(item.principal));
    assert.deepEqual(card.balances.lp.map(v=>String(v.amount)),item.lp);
    assert.deepEqual(card.balances.royalties.map(v=>String(v.amount)),item.royalty);
    assert.equal(card.payouts.length,frame.pins.assets.length);
  }
  for(const k of ['all','day']){
    const actual=view.earned[k].map(v=>[v.asset,String(v.individual),String(v.collective),
      String(v.royalties),v.price===null?null:String(v.price)]);
    assert.deepEqual(actual,x[k]);
  }
  assert.deepEqual(consumer.current,view);
  records.push([x.block,view.cards.length,seen.size]);
}

async function reject(sample,expr,label){
  frame=sample;
  seen.clear();
  await assert.rejects(consumer.load(frame.pins),expr);
  assert.equal(consumer.current,undefined);
  refused.push(label);
}
const last=frames.at(-1),start=frames.at(-4);
const page=f=>Object.keys(f.paths).find(p=>p.includes('/aggregate/')&&p.endsWith('/4'));
const cross=structuredClone(last);
cross.paths[page(cross)]=start.paths[page(start)];
await reject(cross,/anchor identity/,'stale page');
const price=structuredClone(last);
price.paths[page(price)].earnings.all_time[0].usd_at_current_price_18.royalties='1';
await reject(price,/price component/,'invented USD');
const wrong=structuredClone(last);
const card=Object.keys(wrong.paths).find(p=>p.includes('/card/'));
wrong.paths[card].owner=frames.at(-2).pins.owner;
await reject(wrong,/NFT identity/,'wrong owner');
frame=last;
seen.clear();
await consumer.load(frame.pins);
elapsed=119999;
assert.ok(consumer.current);
elapsed=120000;
assert.equal(consumer.current,undefined);
console.log(JSON.stringify({records,refused,expired_ms:elapsed}));
