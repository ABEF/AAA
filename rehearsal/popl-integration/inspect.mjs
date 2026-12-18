// The same verifier runs in Node and in a network-isolated Chromium page.
export async function inspect(base,{p,items,ids,prices,plan,options={}}) {
  const {reviewedPosition}=await import(base+'reader.js');
  const {inventory}=await import(base+'art.js');
  const {selection,checkPlan,estimate}=await import(base+'claims.js');
  const a=items[0].provenance;
  p.artwork=inventory(p);
  p.lpAssets=p.assets.slice(0,2).map(x=>x.address);
  p.royaltyAssets=p.assets.filter(x=>x.symbol!=='ZZZ').map(x=>x.address);
  const s={owner:p.owner,ids,offset:0,mintedCount:1000,block:a.block_number,
    hash:a.block_hash,timestamp:a.block_timestamp,lifecycle:items[0].lifecycle,
    deployment:{deployment_block:a.deployment_block,deployment_block_hash:a.deployment_block_hash},
    quotes:new Map(Object.entries(prices).map(([k,v])=>[k,BigInt(v)*10n**18n]))};
  s.cards=items.map((item,i)=>reviewedPosition(p,s,ids[i],item));
  const read=()=>{throw Error('Unexpected follow-up read')};
  const signal=new AbortController().signal;
  const group=await selection(p,s,read,signal,undefined,options);
  const output={body:group.body,held:group.retained.map(x=>[x.descriptor.symbol,x.reason,String(x.value)]),
    missing:group.unknown.length,scanned:group.scanned,more:!!group.next};
  if(plan) {
    const checked=await checkPlan(p,s,group,plan,read,signal,()=>s.timestamp);
    output.accepted=checked.accepted.map(x=>x.claim);
    output.deferred=checked.deferred.map(x=>x.claim);
    if(checked.accepted.length) {
      const quote=estimate(s,checked.accepted,checked.fee);
      output.gross=quote.gross?.toString()??null;
      output.net=quote.net?.toString()??null;
    }
  }
  return output;
}
