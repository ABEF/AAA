// Independent, offline CAR read. No daemon, pin, gateway or site configuration.
import { CarIndexedReader } from '@ipld/car/indexed-reader';
import { exporter } from 'ipfs-unixfs-exporter';
import { createHash } from 'node:crypto';
import { createReadStream, readFileSync, writeFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import assert from 'node:assert/strict';

const [folder, output] = process.argv.slice(2);
const receipt = JSON.parse(readFileSync(join(folder,'IMPORT.json')));
const root = 'bafybeih6opdesrpb6hvle5ccui6ojfyaxgwawgfwi6mft4t2hopji6cxwy';
const pin = '86a01a5af3197e7009b961eb99e43e1f2ddcce8e4bd13da0fa35bff15a6adb70';
const sha = data => createHash('sha256').update(data).digest('hex');
const file = join(folder,'artwork.car');
assert.equal(root,receipt.cid);
assert.equal(statSync(file).size,receipt.car_bytes);
assert.ok(receipt.car_bytes < 512*1024**2);
const hash = createHash('sha256');
for await (const chunk of createReadStream(file)) hash.update(chunk);
assert.equal(hash.digest('hex'),receipt.car_sha256);
const car = await CarIndexedReader.fromFile(file);
const accessed = new Set(), cache = new Map();
const store = {
  async *get(cid) {
    const key = cid.toString();
    if (cache.has(key)) { yield cache.get(key); return; }
    const {bytes} = await car.get(cid);
    assert.ok(bytes.length <= 2*1024**2 && cid.multihash.code === 18);
    assert.equal(sha(bytes),Buffer.from(cid.multihash.digest).toString('hex'));
    accessed.add(key);
    if (cid.code === 112 && cache.size < 512) cache.set(key,bytes);
    yield bytes;
  }
};
async function content(path, expected) {
  const entry = await exporter(root+'/'+path,store);
  assert.ok(['raw','file'].includes(entry.type) && entry.size <= 16n*1024n**2n);
  const bytes = [];
  for await (const chunk of entry.content()) bytes.push(chunk);
  const data = Buffer.concat(bytes);
  assert.equal(BigInt(data.length),entry.size);
  assert.equal(sha(data),expected,path);
  return data;
}
try {
  assert.deepEqual((await car.getRoots()).map(x=>x.toString()),[root]);
  const manifest = JSON.parse(await content('SHA256-manifest.json',pin));
  const catalog = JSON.parse(await content('packed-catalog.json',manifest.catalog_sha256));
  const files = Object.entries(manifest.files);
  assert.equal(files.length,5569);
  for(const [name,v] of files) assert.equal((await content(name,v.sha256)).length,v.bytes);
  const order = readFileSync(new URL('../../evidence/v12-sale-content-20261213/ORDER.csv',import.meta.url),
                             'utf8').trim().split(/\r?\n/).slice(1);
  assert.equal(order.length,1000);
  const all = new Set();
  for (const [i,row] of order.entries()) {
    const [ordinal, rarity, weight, base] = row.split(',');
    assert.equal(ordinal,String(i+1));
    assert.equal(base,catalog.ordinalBaseNames[i]);
    assert.equal(base.split('-').at(-1),rarity.toLowerCase());
    assert.equal(Number(weight),['Commun','Rare','Legendary'].indexOf(rarity)+1);
    for(const stage of ['dormant','activated','enhanced','singularity']) {
      const stem = base+'-'+stage;
      assert.ok(manifest.files[stem+'.svg'] && manifest.files['metadata/'+stem+'.json']);
      all.add(stem);
    }
  }
  const blocks = new Set();
  for await(const cid of car.cids()) blocks.add(cid.toString());
  assert.deepEqual(accessed,blocks);
  assert.equal(all.size,2168);
  const result = {...receipt, verified_blocks:blocks.size, verified_files:files.length+2,
    ordinal_lookups:4*order.length, distinct_ordinal_images:all.size,
    artwork_order_hash:catalog.artworkOrderHash, independent_reader:'@ipld/car 6.2.1 + ipfs-unixfs-exporter 16.2.7',
    gateway_checked:false, marketplace_checked:false};
  writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
  console.log('Verified',blocks.size,'unique blocks and',result.verified_files,'files');
} finally { await car.close(); }
