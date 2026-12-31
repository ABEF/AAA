// Run from the contract root with Node 24 and the website root as argument.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
const file=resolve(process.argv[2],'v12','transport.js');
const digest=createHash('sha256').update(readFileSync(file)).digest('hex');
assert.equal(digest,JSON.parse(readFileSync('release/popl.json')).website_sha256['transport.js']);
globalThis.location={origin:'http://127.0.0.1:18888'};
const {portfolioRead,request}=await import(pathToFileURL(file));
const signal=()=>new AbortController().signal;
const read=s=>portfolioRead('/v1/protocol',s);
let calls=0,reply;
globalThis.fetch=async (url,options)=>{
  calls++;
  assert.equal(url.origin,location.origin);
  return reply(options);
};
function busy(retry='1',status=429){
  return new Response(null,{status,headers:retry?{'Retry-After':retry}:{}});
}
for(const header of ['', '00', '4','-1','1.5']){
  const before=calls;
  reply=()=>busy(header);
  await assert.rejects(read(signal()));
  assert.equal(calls,before+1);
}
reply=()=>busy('1',503);
await assert.rejects(read(signal()));
assert.equal(calls,6);
for(const path of ['/v1/claims/plan','/v1/transactions/prepare','/v1/activation/prepare']){
  let sent=false;
  reply=options=>{sent=options.method==='POST';return busy();};
  await assert.rejects(request(path,signal(),{}));
  assert.ok(sent);
}
assert.equal(calls,9);
reply=()=>busy();
await assert.rejects(read(signal()),/Read capacity busy/);
assert.equal(calls,12);
const stop=new AbortController();
const stopped=read(stop.signal);
setTimeout(()=>stop.abort(),50);
await assert.rejects(stopped,{name:'AbortError'});
assert.equal(calls,13);
const shared=signal();
reply=()=>((calls-13)%3 ? busy() : Response.json({ok:true}));
for(let i=0;i<3;i++)assert.deepEqual(await read(shared),{ok:true});
await assert.rejects(read(shared),/Read capacity busy/);
assert.equal(calls,23);
console.log(JSON.stringify({transport_sha256:digest,invalid_headers:5,unretried_503:1,
  unretried_post_routes:3,attempts_per_read:3,cancelled_backoff:true,retries_per_view:6,
  synthetic_fetches:calls,node:process.version}));
