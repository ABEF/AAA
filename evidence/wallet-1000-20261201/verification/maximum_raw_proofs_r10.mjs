// NEW independent final-current proof. Historical prefix references were
// separately read and reviewed; every current amount below is read in-window.
const ZERO='0x'+'0'.repeat(40),UINT=2n**256n;
const SELECTORS={"balanceOf(address)":"0x70a08231","mintedCount()":"0xcf721b15","activationCount()":"0x6af411cd","totalWeight()":"0x96c82e57","royaltiesOpen()":"0x1c58ff95","liabilities(address)":"0xb01083e2","orphaned(address)":"0x82a4b332","directLiabilities(address)":"0x7ef3635c","pending(address)":"0x5eebea20","openingPool(address)":"0x4a1eb9fd","bucketCount()":"0xc2f5673e","bucketAt(uint256)":"0x775c1893","bucketTotalShares(uint256)":"0x21d15169","group(uint256)":"0x0bd0e7fa","accounting(bytes32)":"0xb95559a1","validateExitPrice(bytes32)":"0x897051c6","portfolioAmounts(uint256)":"0x23e1c621","compoundBalance(uint256,address)":"0x112b3443","value(address,uint256)":"0x0f8b27d7","allocationTree(uint256)":"0x62e32be5","claimableComponents(uint256,address)":"0xe539ae5b","claimable(uint256,address)":"0xa0c7f71c","currentLPValue(uint256)":"0x4ccc76d9"};
const need=(value,reason)=>{if(!value)throw Error(reason);};
const amount=value=>{need(typeof value==='string'&&/^(0|[1-9][0-9]{0,77})$/.test(value),'Exact decimal amount required');const n=BigInt(value);need(n<UINT,'Amount exceeds uint256');return n;};
const word=value=>{const n=typeof value==='bigint'?value:typeof value==='number'?BigInt(value):value.startsWith('0x')?BigInt(value):amount(value);need(n>=0n&&n<UINT,'Static input exceeds uint256');return n.toString(16).padStart(64,'0');};
const q=value=>{need(typeof value==='string'&&/^0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)$/.test(value),'Exact RPC quantity required');return BigInt(value);};
const tuple=(raw,count)=>{need(typeof raw==='string'&&new RegExp('^0x[0-9a-fA-F]{'+count*64+'}$').test(raw),'Malformed independent static reply');return Array.from({length:count},(_,i)=>BigInt('0x'+raw.slice(2+64*i,66+64*i)));};
const parallel=async(items,count,work)=>{let cursor=0;const result=[];await Promise.all(Array.from({length:Math.min(count,items.length)},async()=>{while(cursor<items.length){const i=cursor++;result[i]=await work(items[i],i);}}));return result;};

export function independentReader(api,manifest,anchor,proof){
  need(proof?.schema===1&&proof.chain_id===4663&&proof.owner&&proof.all1000_same_owner===true&&proof.no_claims_conversions_transfers_or_postprefix_share_changes===true,'Reviewed finite independent reference required');
  need(proof.shares.length===1000&&proof.assets.length===66&&proof.royalty_assets.length===65&&proof.cards_prefix.length===8,'Independent maximum scope differs');
  const block={blockHash:anchor.block_hash,requireCanonical:true},queue=[];let active=0,reads=0,maximumInFlight=0;
  const guard=()=>need(Date.now()>=anchor.block_timestamp*1000&&Date.now()<(anchor.block_timestamp+120)*1000,'Independent final snapshot expired or future');
  const pump=()=>{while(active<4&&queue.length){const {method,params,resolve,reject}=queue.shift();active++;maximumInFlight=Math.max(maximumInFlight,active);Promise.resolve().then(()=>{guard();reads++;need(reads<=1536,'Independent final read budget exceeded');return api.reader.request({method,params});}).then(value=>{guard();return value;}).then(resolve,reject).finally(()=>{active--;pump();});}};
  const rpc=(method,params)=>new Promise((resolve,reject)=>{guard();need(['eth_chainId','eth_blockNumber','eth_getBlockByNumber','eth_getCode','eth_call','eth_getBalance'].includes(method),'Independent reads only');need(queue.length<32,'Independent read queue exceeded');queue.push({method,params,resolve,reject});pump();});
  const call=async(role,signature,args=[],count=1,gas=500000)=>{
    need(manifest.contracts[role]&&SELECTORS[signature],'Unknown fixed independent getter');
    const raw=await rpc('eth_call',[{to:manifest.contracts[role].address,data:SELECTORS[signature]+args.map(word).join(''),gas:'0x'+gas.toString(16)},block]);return tuple(raw,count);
  };
  const balance=async(role,asset)=>{
    const holder=manifest.contracts[role].address;
    if(asset===ZERO)return q(await rpc('eth_getBalance',[holder,block]));
    need(proof.assets.includes(asset),'Unadmitted balance token');
    const raw=await rpc('eth_call',[{to:asset,data:SELECTORS['balanceOf(address)']+word(holder),gas:'0xc350'},block]);return tuple(raw,1)[0];
  };
  const one=async(...args)=>(await call(...args))[0];
  const currentCard=async identifier=>{
    const [lp,royalties,nft]=await Promise.all([
      parallel(proof.pair,2,async asset=>[asset,await call('rewards','claimableComponents(uint256,address)',[identifier,asset],2,500000)]),
      parallel(proof.royalty_assets,2,async asset=>[asset,await one('royalties','claimable(uint256,address)',[identifier,asset],1,1000000)]),
      call('nft','currentLPValue(uint256)',[identifier],2,1000000)]);
    need(nft[0]===1n,'Actual independent NFT valuation unavailable');
    return {token_id:identifier,lp:Object.fromEntries(lp),royalties:Object.fromEntries(royalties),lpValue:nft[1]};
  };
  return {rpc,call,one,balance,currentCard,block,guard,counts:()=>({reads,maximum_in_flight:maximumInFlight,pending:queue.length,active})};
}

export async function verifyFinal(api,manifest,anchor,proof,financials,cards){
  const r=independentReader(api,manifest,anchor,proof),started=performance.now(),cutoff=anchor.block_timestamp-86400;
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  need(same(proof.assets,[...manifest.reward_assets].sort((a,b)=>a.address.localeCompare(b.address)).map(a=>a.address)),'Independent descriptor identity differs');
  const ids=proof.shares.map(([id])=>id);
  need(ids.length===1000&&ids.every((id,i)=>amount(id)>0n&&(!i||amount(ids[i-1])<amount(id)))&&new Set(ids).size===1000,'Final literal NFT IDs differ');
  const inventoryDigest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(ids.join(','))))).map(v=>v.toString(16).padStart(2,'0')).join('');
  need(financials.inventory.inventory_sha256===inventoryDigest,'Final complete inventory digest differs');
  need(same(financials.inventory.token_ids,ids)&&financials.inventory.count===1000&&financials.inventory.complete===true,'Literal complete inventory differs');
  const prefix=await r.rpc('eth_getBlockByNumber',['0x'+BigInt(proof.prefix.number).toString(16),false]);
  need(prefix.hash===proof.prefix.hash&&Number(q(prefix.timestamp))===Number(BigInt(proof.prefix.timestamp)),'Historical prefix canonical proof differs');
  const through=proof.through_block;let previous=through.hash;
  const number=Number(BigInt(through.number));
  need(Number.isSafeInteger(number)&&anchor.block_number>=number&&anchor.block_number-number<=16,'Finite empty-head ancestry exceeds reviewed bound');
  const incomeHeader=await r.rpc('eth_getBlockByNumber',['0x'+number.toString(16),false]);need(incomeHeader.hash===through.hash&&typeof incomeHeader.stateRoot==='string'&&/^0x[0-9a-fA-F]{64}$/.test(incomeHeader.stateRoot),'Actual income history anchor/state commitment differs');
  for(let n=number+1;n<=anchor.block_number;n++){
    const header=await r.rpc('eth_getBlockByNumber',['0x'+n.toString(16),false]);
    need(Number(q(header.number))===n&&Number(q(header.timestamp))<=anchor.block_timestamp&&header.parentHash===previous&&Array.isArray(header.transactions)&&header.transactions.length===0&&header.stateRoot===incomeHeader.stateRoot,'Unexpected post-income transaction, state or ancestry');previous=header.hash;
  }
  need(previous===anchor.block_hash,'Final income ancestry does not reach original wallet anchor');
  need((await r.one('nft','balanceOf(address)',[proof.owner]))===1000n&&(await r.one('nft','mintedCount()'))===1000n&&
       (await r.one('royalties','activationCount()'))===1000n&&(await r.one('royalties','totalWeight()'))===1500n&&(await r.one('royalties','royaltiesOpen()'))===1n,'Actual complete owner/active/opening state differs');
  const expected=Object.fromEntries(['all_time','last_24h'].map(period=>[period,Object.fromEntries(proof.assets.map(asset=>[asset,[0n,0n,0n]]))]));
  for(const [block,timestamp,asset,personal,collective]of proof.lp_credits){
    need(block<=number&&timestamp<=anchor.block_timestamp,'Literal LP credit exceeds authenticated history');
    for(const period of timestamp>cutoff?['all_time','last_24h']:['all_time']){expected[period][asset][0]+=amount(personal);expected[period][asset][1]+=amount(collective);}
    if(block>Number(BigInt(proof.prefix.number)))need(timestamp>cutoff,'Postprefix credit outside current day requires a new independent temporal reference');
  }
  for(const [block,timestamp,asset,total]of proof.royalty_credits){
    need(block<=number&&timestamp<=anchor.block_timestamp,'Literal royalty credit exceeds authenticated history');
    for(const period of timestamp>cutoff?['all_time','last_24h']:['all_time'])expected[period][asset][2]+=amount(total);
    if(block>Number(BigInt(proof.prefix.number)))need(timestamp>cutoff,'Postprefix royalty outside current day requires a new independent temporal reference');
  }
  for(const period of ['all_time','last_24h']){
    const rows=financials.earnings[period];need(rows.length===66,'Full wallet currency/period missing');
    for(const row of rows){const wanted=expected[period][row.asset];need(wanted&&['lp_individual','lp_collective','royalties'].every((name,i)=>amount(row[name+'_raw'])===wanted[i]),'Wallet income differs from independent literal credit totals');}
  }
  const liabilities={};
  for(const asset of proof.pair){
    const [liability,orphan,direct,backing]=await Promise.all([r.one('rewards','liabilities(address)',[asset]),r.one('rewards','orphaned(address)',[asset]),r.one('rewards','directLiabilities(address)',[asset]),r.balance('rewards',asset)]);
    need(orphan===0n&&direct===0n&&liability===expected.all_time[asset][0]+expected.all_time[asset][1]&&backing>=liability,'Actual LP reserve/current units differ');liabilities[asset]=liability;
  }
  const royaltyRows=await parallel(proof.royalty_assets,4,async asset=>{
    const [liability,pending,opening,orphan,backing]=await Promise.all([r.one('royalties','liabilities(address)',[asset]),r.one('royalties','pending(address)',[asset],1,1000000),r.one('royalties','openingPool(address)',[asset]),r.one('royalties','orphaned(address)',[asset]),r.balance('royalties',asset)]);
    need(pending===0n&&opening===0n&&orphan===0n&&liability===expected.all_time[asset][2]&&backing===liability,'Actual original-currency royalty backing/claimable units differ');return [asset,liability];
  });
  const royalties=Object.fromEntries(royaltyRows),bucket=amount(proof.bucket),supply=amount(proof.supply);
  need(await r.one('vault','bucketCount()')===1n&&await r.one('vault','bucketAt(uint256)',[0n])===bucket&&await r.one('vault','bucketTotalShares(uint256)',[bucket])===supply,'Actual logical bucket/supply differs');
  const group=await r.call('vault','group(uint256)',[bucket],8);need(group[1]>0n&&group[7]===1n,'Actual main LP is not active');
  const pool='0x'+group[0].toString(16).padStart(64,'0'),config=await r.call('pools','accounting(bytes32)',[pool],14);
  need(config[0]===0n&&config[1]===BigInt(proof.pair[1]),'Actual fixed native/fixedZZZ pair differs');
  const [validatedSpot]=await r.call('strategy','validateExitPrice(bytes32)',[pool],1,1000000);
  need(validatedSpot>0n&&validatedSpot<2n**160n,'Independent validated uint160 spot differs');
  const [physical,compound]=await Promise.all([r.call('liquidity','portfolioAmounts(uint256)',[group[1]],2,1000000),Promise.all(proof.pair.map(asset=>r.one('fees','compoundBalance(uint256,address)',[bucket,asset])))]);
  const values=await Promise.all(proof.pair.map((asset,i)=>r.one('oracle','value(address,uint256)',[asset,physical[i]+group[2+i]+compound[i]],1,1000000)));
  const nav=values[0]+values[1];let marked=0n,shareSum=0n;
  for(const [id,shares]of proof.shares){const count=amount(shares);need(count>0n,'Final literal NFT shares are zero');marked+=nav*count/supply;shareSum+=count;}
  need(shareSum===supply,'Final literal shares differ from actual denominator');
  need(financials.totals.lp_usd_18===marked.toString()&&financials.totals.claimable_eth_wei===(liabilities[ZERO]+royalties[ZERO]).toString(),'Complete wallet current LP/native rewards differ from independent actual totals');
  const ownTree=await r.call('rewards','allocationTree(uint256)',[bucket],3),collective=await r.call('rewards','allocationTree(uint256)',[0n],3);
  need(ownTree[0]===supply&&collective[0]===1000n&&proof.pair.every((asset,i)=>ownTree[i+1]+collective[i+1]===liabilities[asset]),'Actual owner/collective raw totals do not conserve liabilities');
  need(cards.length===8,'Eight completed cards required');
  const current=await parallel(cards,2,card=>r.currentCard(card.token_id));
  const cardProofs=[];
  for(let i=0;i<8;i++){
    const card=cards[i],actual=current[i],prior=proof.cards_prefix[i],share=proof.shares[i];
    need(card.token_id===prior.token_id&&card.token_id===share[0]&&card.owner===proof.owner&&actual.lpValue===nav*amount(share[1])/supply&&card.position.current_lp_value.raw===actual.lpValue.toString(),'Independent card owner/NAV differs');
    for(const row of card.claimable.lp)need(amount(row.raw)===actual.lp[row.asset].reduce((a,b)=>a+b,0n),'Card LP claimable differs');
    for(const row of card.claimable.royalties)need(amount(row.raw)===actual.royalties[row.asset],'Card original-currency claimable differs');
    for(const period of ['all_time','last_24h'])for(const row of card.earnings[period]){
      const currentLP=actual.lp[row.asset]??[0n,0n],oldLP=prior.lp[row.asset]?.map(amount)??[0n,0n];
      const currentRoyalty=actual.royalties[row.asset]??0n,oldRoyalty=prior.royalties[row.asset]===undefined?0n:amount(prior.royalties[row.asset]);
      const wanted=period==='all_time'?[...currentLP,currentRoyalty]:[currentLP[0]-oldLP[0],currentLP[1]-oldLP[1],currentRoyalty-oldRoyalty];
      need(wanted.every(n=>n>=0n)&&['lp_individual','lp_collective','royalties'].every((name,j)=>amount(row[name+'_raw'])===wanted[j]),'Card income differs from independent current/prefix original-currency amounts');
    }
    cardProofs.push({token_id:card.token_id,all66_currencies:true,all_time_and_full24h:true,current_values_read_during_journey:true,historical_prefix_reference_reused:true,own_NFT_LP_value_rechecked:true});
  }
  r.guard();return {complete:true,scope:'Current actual global balances and eight complete raw66-currency cards, literal indexed-income totals, rational per-NFT marked NAV. Immutable historical prefix references explicitly reused; not a cryptographic log completeness proof.',
    complete_summary:{complete:true,verified_NFTs:1000},current_RPC:r.counts(),elapsed_ms:performance.now()-started,lp_usd_18:marked.toString(),claimable_eth_wei:(liabilities[ZERO]+royalties[ZERO]).toString(),cards:cardProofs,full_window_seconds:86400};
}

// NEW finite all-one-owner summary proof. This reads actual current books/NAV;
// it does not replay the production engine or infer income from a claim.
export async function verifyCompleteSummary(api,manifest,anchor,proof,summary){
  const r=independentReader(api,manifest,anchor,proof),started=performance.now();
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),ids=proof.shares.map(([id])=>id);
  need(manifest.schema===5&&manifest.wallet_summary_profile===1&&
       same(proof.assets,[...manifest.reward_assets].sort((a,b)=>a.address.localeCompare(b.address)).map(a=>a.address)),
       'Reviewed complete-summary selector and currencies differ');
  need(summary?.schema===1&&summary.kind==='fixed_block_complete_wallet_summary'&&summary.available===true&&
       summary.complete===true&&summary.count===1000&&summary.verified_count===1000&&
       summary.chain_id===manifest.chain_id&&summary.wallet===proof.owner&&
       summary.nft_contract===manifest.contracts.nft.address&&same(summary.token_ids,ids),
       'Actual complete-summary inventory differs from all1000 literal holdings');
  need(ids.every((id,i)=>amount(id)>0n&&(!i||amount(ids[i-1])<amount(id)))&&
       new Set(ids).size===1000,'Literal complete-summary IDs differ');
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(ids.join(','))))).map(v=>v.toString(16).padStart(2,'0')).join('');
  need(summary.inventory_sha256===digest&&summary.provenance?.block_number===anchor.block_number&&
       summary.provenance.block_hash===anchor.block_hash&&summary.provenance.block_timestamp===anchor.block_timestamp&&
       summary.provenance.configuration_sha256===manifest.projection_sha256&&summary.provenance.accounting_version===7&&
       summary.provenance.finality==='confirmation_depth_only'&&summary.provenance.protocol_finalized===false&&
       summary.provenance.eip1898_require_canonical===true&&summary.history?.available===true&&
       summary.history.through_block===anchor.block_number&&summary.history.block_hash===anchor.block_hash&&
       summary.summary&&Object.keys(summary.summary).sort().join()==='claimable_eth_wei,lp_usd_18',
       'Actual complete-summary fixed provenance or totals shape differs');
  const prefix=await r.rpc('eth_getBlockByNumber',['0x'+BigInt(proof.prefix.number).toString(16),false]);
  need(prefix.hash===proof.prefix.hash&&Number(q(prefix.timestamp))===Number(BigInt(proof.prefix.timestamp)),
       'Complete-summary historical prefix is not canonical');
  const through=proof.through_block,number=Number(BigInt(through.number));
  need(Number.isSafeInteger(number)&&anchor.block_number>=number&&anchor.block_number-number<=16,
       'Complete-summary finite ancestry bound differs');
  const incomeHeader=await r.rpc('eth_getBlockByNumber',['0x'+number.toString(16),false]);
  need(incomeHeader.hash===through.hash&&typeof incomeHeader.stateRoot==='string'&&/^0x[0-9a-fA-F]{64}$/.test(incomeHeader.stateRoot),'Complete-summary original income header/state commitment differs');
  let previous=through.hash;
  for(let n=number+1;n<=anchor.block_number;n++){
    const header=await r.rpc('eth_getBlockByNumber',['0x'+n.toString(16),false]);
    need(Number(q(header.number))===n&&Number(q(header.timestamp))<=anchor.block_timestamp&&
         header.parentHash===previous&&Array.isArray(header.transactions)&&header.transactions.length===0&&
         header.stateRoot===incomeHeader.stateRoot,'Complete-summary post-income state or ancestry changed');
    previous=header.hash;
  }
  need(previous===anchor.block_hash,'Complete-summary ancestry does not reach selected anchor');
  need((await r.one('nft','balanceOf(address)',[proof.owner]))===1000n&&
       (await r.one('nft','mintedCount()'))===1000n&&(await r.one('royalties','activationCount()'))===1000n&&
       (await r.one('royalties','totalWeight()'))===1500n&&(await r.one('royalties','royaltiesOpen()'))===1n,
       'Complete-summary actual owner/active/opening scope differs');
  const expectedLP=Object.fromEntries(proof.pair.map(asset=>[asset,0n]));
  let expectedRoyaltyETH=0n;
  for(const [block,timestamp,asset,personal,collective]of proof.lp_credits){
    need(block<=number&&timestamp<=anchor.block_timestamp&&asset in expectedLP,
         'Complete-summary literal LP credit exceeds authenticated history');
    expectedLP[asset]+=amount(personal)+amount(collective);
  }
  for(const [block,timestamp,asset,total]of proof.royalty_credits){
    need(block<=number&&timestamp<=anchor.block_timestamp,'Complete-summary literal royalty exceeds history');
    if(asset===ZERO)expectedRoyaltyETH+=amount(total);
  }
  const liabilities={};
  for(const asset of proof.pair){
    const [liability,orphan,direct,backing]=await Promise.all([
      r.one('rewards','liabilities(address)',[asset]),r.one('rewards','orphaned(address)',[asset]),
      r.one('rewards','directLiabilities(address)',[asset]),r.balance('rewards',asset)]);
    need(orphan===0n&&direct===0n&&liability===expectedLP[asset]&&backing>=liability,
         'Complete-summary actual LP backed liability differs');
    liabilities[asset]=liability;
  }
  const [royaltyETH,pending,opening,orphan,royaltyBacking]=await Promise.all([
    r.one('royalties','liabilities(address)',[ZERO]),r.one('royalties','pending(address)',[ZERO],1,1000000),
    r.one('royalties','openingPool(address)',[ZERO]),r.one('royalties','orphaned(address)',[ZERO]),r.balance('royalties',ZERO)]);
  need(pending===0n&&opening===0n&&orphan===0n&&royaltyETH===expectedRoyaltyETH&&royaltyBacking===royaltyETH,
       'Complete-summary actual native royalty liabilities differ');
  const bucket=amount(proof.bucket),supply=amount(proof.supply);
  need(supply>0n,'Actual LP supply is zero');
  need(await r.one('vault','bucketCount()')===1n&&await r.one('vault','bucketAt(uint256)',[0n])===bucket&&
       await r.one('vault','bucketTotalShares(uint256)',[bucket])===supply&&supply>0n,
       'Complete-summary actual bucket denominator differs');
  const group=await r.call('vault','group(uint256)',[bucket],8);
  need(group[1]>0n&&group[7]===1n,'Complete-summary actual main position is not active');
  const pool='0x'+group[0].toString(16).padStart(64,'0'),config=await r.call('pools','accounting(bytes32)',[pool],14);
  need(config[0]===0n&&config[1]===BigInt(proof.pair[1]),'Complete-summary actual native/ZZZ pair differs');
  const [spot]=await r.call('strategy','validateExitPrice(bytes32)',[pool],1,1000000);
  need(spot>0n&&spot<2n**160n,'Complete-summary validated uint160 price differs');
  const [physical,compound]=await Promise.all([
    r.call('liquidity','portfolioAmounts(uint256)',[group[1]],2,1000000),
    Promise.all(proof.pair.map(asset=>r.one('fees','compoundBalance(uint256,address)',[bucket,asset])))]);
  const values=await Promise.all(proof.pair.map((asset,i)=>
    r.one('oracle','value(address,uint256)',[asset,physical[i]+group[2+i]+compound[i]],1,1000000)));
  const nav=values[0]+values[1];let marked=0n,shareSum=0n;
  for(const [,rawShares]of proof.shares){const shares=amount(rawShares);marked+=nav*shares/supply;shareSum+=shares;}
  const own=await r.call('rewards','allocationTree(uint256)',[bucket],3),collective=await r.call('rewards','allocationTree(uint256)',[0n],3);
  need(shareSum===supply&&own[0]===supply&&collective[0]===1000n&&
       proof.pair.every((asset,i)=>own[i+1]+collective[i+1]===liabilities[asset]),
       'Complete-summary literal shares or actual LP conservation differs');
  const native=liabilities[ZERO]+royaltyETH;
  need(summary.summary.lp_usd_18===marked.toString()&&summary.summary.claimable_eth_wei===native.toString(),
       'Complete-summary actual per-NFT marked LP or native total differs');
  const last=await r.rpc('eth_getBlockByNumber',['0x'+anchor.block_number.toString(16),false]);
  need(last.hash===anchor.block_hash&&Number(q(last.timestamp))===anchor.block_timestamp,
       'Complete-summary final canonical anchor differs');
  r.guard();
  return {complete:true,verified_NFTs:1000,current_RPC:r.counts(),elapsed_ms:performance.now()-started,
    lp_usd_18:marked.toString(),claimable_eth_wei:native.toString(),
    scope:'Finite all1000-same-owner literal rights, actual current backed native books and rational per-NFT marked NAV; not lineage/provider or arbitrary-history proof.'};
}
