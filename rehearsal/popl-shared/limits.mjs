// Model only the wait clock. No live HTTP or wallet requests.
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {join} from 'node:path';
const {admittedView,portfolioRead,request}=await import(pathToFileURL(join(process.argv[2],'web/v12/transport.js')));
globalThis.location={origin:'http://127.0.0.1:18887'};
let clock=0,calls=[],waits=[],codes=[];
Object.defineProperty(globalThis,'performance',{value:{now:()=>clock}});
globalThis.setTimeout=(fn,ms)=>{
  const timer={stopped:false};
  if(ms!==30000 && ms!==360000)queueMicrotask(()=>{if(!timer.stopped){clock+=ms;fn();}});
  return timer;
};
globalThis.clearTimeout=t=>{t.stopped=true;};
globalThis.fetch=async (url,opt)=>{
  calls.push([url.pathname,opt.method||'GET']);
  const [status,seconds]=codes.shift()||[200];
  return new Response('{}',{status,headers:{'content-type':'application/json',...(seconds?{'retry-after':seconds}:{})}});
};
const start='/v1/protocol',next='/v1/nfts/1/card/at/100/0x'+'1'.repeat(64),busy=[429,'10'];
function exercise(rows,n=1,stop=false){
  codes=rows.slice();calls=[];waits=[];
  const ctl=new AbortController();
  return admittedView(ctl.signal,async prior=>{
    const signal=new AbortController().signal;
    await portfolioRead(start,signal,prior);
    for(let i=0;i<n;i++)await portfolioRead(next,signal,prior);
  },seconds=>{waits.push(seconds);if(stop)ctl.abort();});
}
await exercise([busy,busy]);
assert.deepEqual(calls.map(c=>c[0]),[start,start,start,next]);
assert.ok(waits.length===2 && waits[0]>=10 && waits[0]<=12 && waits[1]>=60 && waits[1]<=62);
await assert.rejects(exercise([busy,busy,busy]));
assert.equal(calls.length,3);
await assert.rejects(exercise([busy],1,true),{name:'AbortError'});
assert.equal(calls.length,1);
for(const invalid of [[503,'10'],[429,'4'],[429,'010'],[429,'0'],[429], [429,'0.5']]){
  await assert.rejects(exercise([invalid]));
  assert.equal(calls.length,1);
}
await assert.rejects(exercise([[200],busy,busy,busy]));
assert.deepEqual(calls.map(c=>c[0]),[start,next,next,next]);
assert.deepEqual(waits,[]);
await assert.rejects(exercise([busy,busy,[200],busy,busy,[200],busy,busy,[200],busy],3));
assert.equal(calls.length,10);
assert.equal(calls.filter(c=>c[0]===start).length,3);
for(const p of ['/v1/transactions/prepare','/v1/activation/prepare','/v1/claims/plan']){
  calls=[];codes=[busy];
  await assert.rejects(request(p,new AbortController().signal,{review:true}));
  assert.deepEqual(calls,[[p,'POST']]);
}
console.log('PASS admission waits, exhaustion, cancellation, terminal statuses, shared retry budget and all unsigned POST paths');
