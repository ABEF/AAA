"""Replay each alternative at the historical primary block, without future information."""
from collections import Counter
import argparse
import re

from survey import (BLOCK, ROOT, HOSTS, VIEW, Public, call, load, need, save, digest, signed,
                    parse, validate_slot0)
from book_events import candidates
from archive import read_history
from demand import historical


def frames(data,events,contexts):
    primary={(r['block'],r['index']):r for r in read_history()[0]}
    ids=candidates(data['pools'])
    states=[]
    for source in sorted({tuple(c['source']) for c in contexts}):
        f=primary[source]
        block=f['block']
        live=Counter()
        for row in events:
            if row['block']>block:
                break
            if row['kind']=='modify':
                live[row['topics'][1]]+=signed(row['words'][2],128)
        need(min(live.values())>=0,'Negative position inventory')
        group=[c for c in contexts if tuple(c['source'])==source]
        need(len(group)==3 and all(0<=c['at']-f['time']<=300 for c in group),'Snapshot timing')
        for k in ids:
            if live[k]:
                states.append(dict(id=k,block=block,hash=f['block_hash']))
    return states


def anchor_call(frame,sig):
    method,args=call(VIEW,sig,frame['id'])
    args[1]=dict(blockHash=frame['hash'],requireCanonical=True)
    return method,args


def collect(pools,events):
    frameset=frames(pools,events,historical())
    q=Public(x['hash'] for x in frameset)
    q.verify(True)
    rows=[]
    for pos in range(0,len(frameset),60):
        subset=frameset[pos:pos+60]
        values=q.many(HOSTS[0],[anchor_call(f,'getSlot0(bytes32)') for f in subset])
        for frame,data in zip(subset,values,strict=True):
            p,t,protocol,fee=parse(data,4)
            t=signed(t,24)
            validate_slot0(p,t,protocol,fee)
            rows.append(dict(**frame,sqrt_x96=p,tick=t,protocol_fee=protocol,lp_fee=fee))
        print(len(rows),q.posts,flush=True)
    # Independent active liquidity read for at least one pool per source block,
    # rotating across keys. All books checked at the final two-provider anchor.
    blocks=sorted({r['block'] for r in rows})
    groups=[[r for r in rows if r['block']==b] for b in blocks]
    sample=[g[i%len(g)] for i,g in enumerate(groups)]
    values=q.many(HOSTS[0],[anchor_call(f,'getLiquidity(bytes32)') for f in sample])
    for frame,data in zip(sample,values,strict=True):
        frame['liquidity']=parse(data,1)[0]
    q.verify()
    return dict(block=BLOCK,inventory=digest(pools),events=digest(events),rows=rows,
                samples=len(sample),requests=q.count,posts=q.posts)


def gather(folder):
    parts=sorted((load(p) for p in folder.glob('events-*.json')),key=lambda s:s['first'])
    need(parts[0]['first']==54000000 and parts[-1]['last']==137590000
         and all(p['last']+1==n['first'] for p,n in zip(parts,parts[1:])),'Missing ranges')
    need(all(p['data']==digest(p['rows']) and p['anchor']==BLOCK for p in parts),'Events')
    return [r for p in parts for r in p['rows']]


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('inventory','events','output'):
        cli.add_argument(arg)
    args=cli.parse_args()
    for path in vars(args).values():
        need(re.fullmatch('cache-serial-v12-venues-[0-9]{1,3}',path),'Fresh project cache only')
    out=ROOT/args.output
    out.mkdir(exist_ok=False)
    doc=collect(load(ROOT/args.inventory/'POOLS.json'),gather(ROOT/args.events))
    save(out/'ARCHIVE.json',doc)
    print('Archived slots',len(doc['rows']),'L samples',doc['samples'])
