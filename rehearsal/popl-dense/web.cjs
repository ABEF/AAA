// No network. Verify the backend-produced replies before feeding the actual release reader.
const {render}=require('../popl-four/render.cjs');
const {join}=require('node:path');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');

async function run(bundle,base,output) {
  const sums={all_time:[0n,0n],last_24h:[0n,0n]}, seen=new Set(), snapshots=[];
  const views=[4,6].map(n=>JSON.parse(readFileSync(join(base,'private-'+n+'.json'))));
  assert.deepEqual(views[0].pins,views[1].pins);
  for(const {paths,pins,owner,stamp,items} of views){
    const aggregate=paths['/v1/wallets/'+owner+'/aggregate/51/0'];
    assert.equal(aggregate.complete,true);
    assert.equal(aggregate.history.checkpoint.block_number,25);
    assert.equal(aggregate.history.checkpoint.sha256,pins.checkpoint);
    const histories=[];
    for(const card of items){
      const id=card.token_id;
      assert(!seen.has(id));seen.add(id);
      const e=paths['/v1/nfts/'+id+'/earnings/at/51/'+aggregate.history.block_hash];
      assert(e.available && !e.claims_and_conversions_are_income);
      assert.equal(e.window.after_timestamp_exclusive,stamp-86400);
      assert.equal(e.window.through_timestamp_inclusive,stamp);
      assert.equal(e.owner,owner);
      histories.push(e);
      for(const row of e.all_time) {
        const paid=card.previously_claimed.assets.find(a=>a.asset===row.asset);
        const due=k=>BigInt(card.claimable[k].find(a=>a.asset===row.asset)?.raw||0);
        const lp=BigInt(row.lp_individual_raw)+BigInt(row.lp_collective_raw);
        assert.equal(lp,due('lp')+BigInt(paid.lp_raw));
        assert.equal(BigInt(row.royalties_raw),due('royalties')+BigInt(paid.royalties_raw));
        assert.equal(BigInt(paid.total_raw)>0n,card.mint_ordinal===2&&row.asset!==pins.lpAssets[1]);
      }
    }
    for(const period of Object.keys(sums)){
      const totals=aggregate.earnings[period];
      assert.equal(totals.length,3);
      for(const item of totals){
        for(const column of ['lp_individual_raw','lp_collective_raw','royalties_raw']){
          const sum=histories.reduce((acc,h)=>acc+BigInt(h[period].find(r=>r.asset===item.asset)[column]),0n);
          assert.equal(sum,BigInt(item[column]));
        }
        if(item.asset===pins.royaltyAssets[0]) sums[period][0]+=BigInt(item.royalties_raw);
        if(item.asset===pins.royaltyAssets[1]) sums[period][1]+=BigInt(item.royalties_raw);
      }
    }
    snapshots.push({size:items.length,paths:Object.keys(paths).length});
  }
  assert.equal(seen.size,10);
  assert.deepEqual(sums,{all_time:[100441n,301323n],last_24h:[438n,1314n]});
  console.log('Exact 24h and lifetime totals, both wallets verified');
  for(const [i,{paths,pins,owner,stamp,items}] of views.entries())
    snapshots[i].chrome=await render(bundle,paths,pins,owner,stamp,items);
  require('node:fs').writeFileSync(output,JSON.stringify(snapshots),{flag:'wx'});
  console.log(snapshots);
}
run(...process.argv.slice(2)).catch(err=>{console.error(err.message.slice(0,320),err.stack.split('\n').slice(-2));process.exitCode=1;});
