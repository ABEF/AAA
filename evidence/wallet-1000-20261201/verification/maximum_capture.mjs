// NEW lossless bounded evidence encoding only. No economic/consumer changes.
import {writeFile,readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const sha=raw=>createHash('sha256').update(raw).digest('hex');
const compact=value=>JSON.stringify(value)+'\n';
export async function captureMaximum(output,result){
  // Capture the exact consumer JSON once. This preserves JSON's treatment of
  // optional undefined fields without mutating the live result/consumer.
  const original=Buffer.from(compact(result)),serialized=JSON.parse(original);
  const parts=[];let total=0;
  const pack=async(value,label,depth=0)=>{
    if(depth>32)throw Error('Evidence structure exceeds reviewed depth');
    const raw=compact(value),bytes=Buffer.byteLength(raw);
    if(bytes<=1048576){
      if(parts.length>=512||total+bytes>64*1048576)throw Error('Evidence aggregate bounds exceeded');
      const name='PAYLOAD_'+label+'_'+String(parts.length+1).padStart(3,'0')+'.json';
      await writeFile(join(output,name),raw,{flag:'wx'});total+=bytes;
      const item={name,bytes,sha256:sha(Buffer.from(raw))};parts.push(item);return {type:'file',...item};
    }
    if(Array.isArray(value)){
      if(value.length>16){const chunks=[];for(let i=0;i<value.length;i+=16)chunks.push(await pack(value.slice(i,i+16),label,depth+1));return {type:'array_chunks',length:value.length,chunks};}
      const items=[];for(let i=0;i<value.length;i++)items.push(await pack(value[i],label+'I'+i,depth+1));return {type:'array_items',items};
    }
    if(value&&typeof value==='object'){
      const keys=Object.keys(value),values=[];for(const key of keys)values.push(await pack(value[key],label,depth+1));return {type:'object',keys,values};
    }
    if(typeof value==='string'){
      const chunks=[];for(let i=0;i<value.length;i+=16384)chunks.push(await pack(value.slice(i,i+16384),label,depth+1));return {type:'string_chunks',length:value.length,chunks};
    }
    throw Error('Oversized primitive evidence cannot be encoded');
  };
  const unpack=async node=>{
    if(node.type==='file'){
      const raw=await readFile(join(output,node.name));if(raw.length>1048576||raw.length!==node.bytes||sha(raw)!==node.sha256)throw Error('Evidence readback differs');return JSON.parse(raw);
    }
    if(node.type==='object'){const value={};for(let i=0;i<node.keys.length;i++)value[node.keys[i]]=await unpack(node.values[i]);return value;}
    if(node.type==='array_items'){const values=[];for(const item of node.items)values.push(await unpack(item));return values;}
    if(node.type==='array_chunks'){const values=[];for(const item of node.chunks)values.push(...await unpack(item));if(values.length!==node.length)throw Error('Array reconstruction length differs');return values;}
    if(node.type==='string_chunks'){let value='';for(const item of node.chunks)value+=await unpack(item);if(value.length!==node.length)throw Error('String reconstruction length differs');return value;}
    throw Error('Unknown evidence node');
  };
  const {nfts:cards,...wallet}=serialized;if(!Array.isArray(cards)||cards.length!==8)throw Error('Eight complete evidence cards required');
  const walletTree=await pack(wallet,'WALLET'),cardTrees=[];
  for(let i=0;i<8;i++)cardTrees.push(await pack(cards[i],'CARD'+(i+1)));
  const restoredWallet=await unpack(walletTree),restoredCards=[];for(const tree of cardTrees)restoredCards.push(await unpack(tree));
  const keyOrder=Object.keys(serialized),restored={};for(const key of keyOrder)restored[key]=key==='nfts'?restoredCards:restoredWallet[key];
  const reconstructed=Buffer.from(compact(restored));
  if(!original.equals(reconstructed))throw Error('Lossless original consumer JSON reconstruction differs');
  const index={schema:2,kind:'lossless_bounded_wallet_and_eight_card_parts',complete:true,parts,wallet_tree:walletTree,card_trees:cardTrees,
    original_key_order:keyOrder,original_compact_bytes:original.length,original_compact_sha256:sha(original),
    reconstructed_compact_sha256:sha(reconstructed),all_original_fields_preserved:true,all_array_and_object_order_preserved:true,
    per_file_max_bytes:1048576,oversized_array_chunk_max_items:16,part_count:parts.length,total_part_bytes:total};
  const raw=JSON.stringify(index,null,2)+'\n';if(Buffer.byteLength(raw)>1048576)throw Error('Evidence index exceeds one MiB');
  await writeFile(join(output,'PAYLOAD.json'),raw,{flag:'wx'});return {part_count:parts.length,original_compact_bytes:original.length,original_compact_sha256:sha(original),readback_reconstruction_verified:true};
}
