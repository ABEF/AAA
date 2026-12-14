"""Bounded initialization, liquidity and fee history for the alternate pools."""
import argparse
import re
import json

from survey import (BLOCK, CORE, END, HOSTS, POOL, ROOT, TOPICS, ZERO, Public, RangeLimit,
                    digest, load, need, save, unique)
from capture import event, order

FIRST=54_000_000
TYPES=[TOPICS[k] for k in ('init','modify','protocol')]


def candidates(pools):
    return sorted(p['id'] for p in pools if p['fee']<20000 and p['hook']==ZERO and p['id']!=POOL)


def quantities(q,ids,lo,hi,depth=0):
    try:
        # One provider allows several keys over historical ranges. Require both providers
        # on the independently read current inventory and reconcile each final state.
        params=dict(address=CORE,topics=[TYPES,ids],fromBlock=hex(lo),toBlock=hex(hi))
        logs=q.send(HOSTS[0],[('eth_getLogs',[params])])[0]
    except (RangeLimit,TimeoutError):
        need(depth<5 and lo<hi,'Unsupported range')
        mid=(lo+hi)//2
        return quantities(q,ids,lo,mid,depth+1)+quantities(q,ids,mid+1,hi,depth+1)
    need(type(logs) is list and len(logs)<10000,'Incomplete')
    rows=[]
    for item in logs:
        key=item['topics'][1]
        need(key in ids and item['topics'][0] in TYPES,'Unexpected event')
        rows.append(event(item,lo,hi,key))
    order(rows)
    return rows


def capture_book(q,state,out,reuse):
    q.verify()
    inventory=load(state/'POOLS.json')
    keys=candidates(inventory['pools'])
    need(inventory['hash']==BLOCK and len(keys)==46 and all(
        p['block']>=FIRST for p in inventory['pools'] if p['id'] in keys),'Unexpected scope')
    total=0
    for lo in [*range(FIRST,60_000_000,500000),*range(60_000_000,END+1,5000000)]:
        hi=min(lo+(499999 if lo<60_000_000 else 4999999),END)
        name=f'events-{lo}.json'
        if reuse and (reuse/name).is_file():
            # Earlier broad capture can span two bounded subpages. Reuse its
            # in-scope logs only and retain the original capture untouched.
            with (reuse/name).open('rb') as f:
                body=f.read(4*1024**2+1)
            need(len(body)<=4*1024**2,'Subpage bounds')
            piece=json.loads(body,object_pairs_hook=unique)
            need(piece['anchor']==BLOCK and piece['first']==lo and piece['last']==hi
                 and piece['data']==digest(piece['rows']),'Cached event fingerprint')
            piece['rows']=[r for r in piece['rows'] if r['topics'][0] in TYPES]
            piece['data']=digest(piece['rows'])
        else:
            rows=quantities(q,keys,lo,hi)
            piece=dict(anchor=BLOCK,first=lo,last=hi,rows=rows,data=digest(rows))
        save(out/name,piece)
        total+=len(piece['rows'])
        print(hi,total,q.posts,q.total,flush=True)
    q.verify()
    save(out/'receipt.json',dict(total=total,anchor=BLOCK,pools=digest(inventory)))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('state')
    cli.add_argument('output')
    cli.add_argument('--reuse')
    args=cli.parse_args()
    for path in (args.output,args.state,args.reuse):
        need(path is None or re.fullmatch('cache-serial-v12-venues-[0-9]{1,3}',path),'Fresh project cache only')
    out=ROOT/args.output
    out.mkdir(exist_ok=False)
    capture_book(Public(),ROOT/args.state,out,ROOT/args.reuse if args.reuse else None)
