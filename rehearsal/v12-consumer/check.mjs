// Compare the client with the controlled fixture ledger, outside the UI.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { V12Reader } from './reader.mjs';

const [folder,out]=process.argv.slice(2);
const bytes=readFileSync(join(folder,'private.json'));
const {pin,sha256}=JSON.parse(readFileSync(join(folder,'pins.json')));
assert.equal(createHash('sha256').update(bytes).digest('hex'),sha256);
const {responses,expected,startedAt}=JSON.parse(bytes);
let wall=1000*startedAt, calls=0;
const read=async path=>{
  calls++;
  assert.ok(Object.hasOwn(responses,path),'only reviewed GET paths');
  assert.ok(Buffer.byteLength(JSON.stringify(responses[path]))<=1048576);
  return structuredClone(responses[path]);
};
const reader=new V12Reader(read,()=>wall);
const view=await reader.load(pin);
assert.equal(calls,35);
assert.deepEqual(view.ids,expected.ids);
assert.equal(view.cards.length,8);
assert.equal(view.lp,2500n*10n**18n*1000n);
assert.equal(view.native,72n*1000n+16n*BigInt(expected.totalWeight));
function checkIncome(earned,count,weight) {
  for(const [key,lp,royalty] of [['all',72,16],['day',54,9]]){
    assert.equal(earned[key].length,66);
    for(const [i,row] of earned[key].entries()){
      assert.equal(row.asset,pin.assets[i].address);
      assert.equal(row.lp,BigInt(expected.lpAssets.includes(row.asset)?count*lp:0));
      assert.equal(row.royalties,BigInt(expected.royaltyAssets.includes(row.asset)?weight*royalty:0));
      assert.equal(row.price,null);
    }
  }
}
checkIncome(view.earned,1000,expected.totalWeight);
for(const [i,card] of view.cards.entries()){
  assert.deepEqual([card.id,card.ordinal,card.weight],expected.cards[i]);
  checkIncome(card.earned,1,card.weight);
  assert.equal(card.value,2500n*10n**18n);
  assert.equal(card.stage,'enhanced');
  for(const row of card.balances.lp) assert.equal(row.amount,72n);
  for(const row of card.balances.royalties) assert.equal(row.amount,16n*BigInt(card.weight));
}
wall+=120000;
assert.equal(reader.current,undefined);
wall=startedAt*1000;
const rejected=[];
async function mutate(name,index,change,positive=false) {
  let n=0;
  const r=new V12Reader(async path=>{
    const row=await read(path);
    if(n++===index) change(row);
    return row;
  },()=>wall);
  if(positive) return r.load(pin);
  await assert.rejects(r.load(pin));
  assert.ok(n>index);
  assert.equal(r.current,undefined);
  rejected.push(name);
  wall=startedAt*1000;
}
await mutate('old-schema',0,r=>r.provenance.canonical_schema=10);
await mutate('direct-mint',0,r=>r.minting.direct_transaction_preparation_supported=true);
await mutate('wrong-chain',0,r=>r.chain_id=4663);
await mutate('changed-order',0,r=>r.provenance.artwork_order_hash='0x'+'a'.repeat(64));
await mutate('stale-checkpoint',1,r=>r.history.checkpoint.sha256='b'.repeat(64));
await mutate('truncated-list',1,r=>r.token_ids.pop());
await mutate('duplicate-id',1,r=>r.token_ids[1]=r.token_ids[0]);
await mutate('invalid-total',1,r=>r.summary.lp_usd_18='1.5');
await mutate('overflow',1,r=>r.summary.claimable_eth_wei=String(2n**256n));
await mutate('changing-configuration',1,r=>r.provenance.configuration_sha256='0'.repeat(64));
await mutate('wrong-block',2,r=>r.provenance.block_hash='0x'+'c'.repeat(64));
await mutate('lost-confirmation',2,r=>r.provenance.observed_head--);
await mutate('missing-page',2,r=>r.next_asset_offset=8);
await mutate('asset-change',5,r=>r.earnings.selected_asset_ids.reverse());
await mutate('currency-repeat',16,r=>r.asset_ids[5]=r.asset_ids[4]);
await mutate('last-cursor',18,r=>r.next_asset_offset=68);
await mutate('different-owner',18,r=>r.earnings.wallet=pin.vault);
await mutate('hidden-currency',18,r=>r.earnings.last_24h.pop());
await mutate('short-window',18,r=>r.earnings.window.after_timestamp_exclusive++);
await mutate('broken-price',18,r=>r.earnings.all_time[0].usd_at_current_price_18.royalties='0');
await mutate('false-availability',18,r=>r.earnings=null);
await mutate('lp-leg',19,r=>r.position.local_custody.portfolio.physical_legs.pop());
await mutate('recipient',19,r=>r.owner=pin.vault);
await mutate('moved-id',19,r=>r.mint_ordinal++);
await mutate('wrong-weight',19,r=>r.position.royalty_weight=0);
await mutate('stale-artwork',19,r=>r.traits.palette++);
await mutate('royalty-claim',19,r=>r.claimable.royalties[0].conversion_required=true);
await mutate('wrong-end',19,r=>r.royalty_reporting.opening.claims_open_at++);
await mutate('last-card',34,r=>r.token_id=expected.cards[0][0]);
await mutate('different-lifecycle',34,r=>r.lifecycle.paused=true);
await mutate('prior-epoch',34,r=>r.provenance.epochs.push(r.provenance.epochs[0]));
await mutate('deadline',34,()=>wall+=120000);
const partial=await mutate('unavailable page',11,r=>Object.assign(r,{complete:false,verified_count:0,
  earnings:null,earnings_error:'earnings_unavailable'}),true);
assert.equal(partial.earned,null);
assert.deepEqual(partial.ids,view.ids);
assert.equal(partial.native,view.native);
const missing=await mutate('missing total',1,r=>r.summary.lp_usd_18=null,true);
assert.equal(missing.lp,null);
assert.equal(missing.native,view.native);
const delayed=new V12Reader(()=>new Promise(()=>{}),()=>wall);
const abandoned=delayed.load(pin);
delayed.clear();
await assert.rejects(abandoned);
assert.equal(delayed.current,undefined);
const proof={private_capture_sha256:sha256,checkpoint_sha256:pin.checkpoint,chain:31337,
  requests:35,holdings:1000,assets:66,pages:17,cards:8,window_seconds:86400,limit_seconds:120,
  claimable_eth_wei:String(view.native),lp_usd_18:String(view.lp),negative_controls:rejected,
  unavailable_page_kept_inventory:true,nullable_summary:true,interrupted_read_cancelled:true,
  scope:'Local JS validation with controlled clock and fresh Projection responses. No transport, UI, real provider or launch acceptance.',
  service_installed:false,transactions:0,signer:false,production_approved:false};
writeFileSync(out,JSON.stringify(proof,null,2)+'\n',{flag:'wx'});
console.log('Verified',rejected.length,'refusals and exact summary, earnings and card balances');
