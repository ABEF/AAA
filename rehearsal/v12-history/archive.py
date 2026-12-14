"""Lossless public pool logs, compact secondary marks and independent overlap checks."""
from hashlib import sha256
from pathlib import Path
import argparse
import gzip
import json
import re

from capture import (FIRST, LAST, OBSERVER, POOL, ROOT, TOPICS, ZZZ, digest, need, order,
                     raw, unique)

FOLDER = ROOT/'evidence/v12-history-20261214'
LAST_SWAP = 108893163
STOP = 1794105540
SLICE = {'marks':24000,'pool':4800}


def load_file(p):
    need(p.stat().st_size <= 8*1024**2, 'Input size')
    return json.loads(p.read_bytes(), object_pairs_hook=unique)


def check_slices(items, observer):
    low = 65_000_000 if observer else FIRST
    rows = []
    for part in items:
        need(low == part['first'] <= part['last'], 'Noncontiguous history')
        if observer:
            data = part['marks']
            need(part['pool'] == OBSERVER and digest(data) == part['hash'], 'Observer identity')
        else:
            data = part['rows']
            need(part['hashes'] == [digest(data)]*2, 'Provider hashes')
            need(0 <= part['official_missing_times'] <= len(data), 'Timestamp substitutions')
        need(all(low <= (r[0] if observer else r['block']) <= part['last'] for r in data),
             'Event outside slice')
        rows.extend(data)
        low = part['last']+1
    need(low == 1+(LAST_SWAP if observer else LAST), 'Missing history')
    return rows


def verify(rows, marks, meta):
    need(len(rows) == 9500 and len(marks) == meta['secondary']['count'] > 0, 'Counts')
    order(rows)
    keys=load_file(ROOT/'evidence/v10-launch-20261212/PINNED_READS.json')['markets']['pool_spot']
    native='0x'+'0'*40
    for label,pool,fee,hook in [('integration_target',POOL,10020,native),
                                ('hooked_stoa_registry',OBSERVER,0,'0xe5e702641ea86f4ae6cc3cdaed2b886f976be044')]:
        prior=keys[label]
        need(meta['pool' if pool==POOL else 'observer']==pool==prior['pool_id']
             and prior['pool_key_rehash_match'] is True
             and prior['verified_prior_key']==[native,ZZZ,fee,200,hook],'Venue orientation')
    low,offset=FIRST,0
    for a,b,n,hashes in meta['primary_groups']:
        part=rows[offset:offset+n]
        need(low==a<=b and n>=0 and len(part)==n and all(a<=r['block']<=b for r in part)
             and hashes==[digest(part)]*2,'Two-provider coverage')
        low,offset=b+1,offset+n
    need(low==LAST+1 and offset==len(rows),'Historical bounds')
    init = rows[0]
    need(init['kind'] == 'init' and init['block'] == FIRST and
         init['topics'][2:] == ['0x'+'0'*64, '0x'+'0'*24+ZZZ[2:]] and
         init['words'][:3] == [10020,200,0], 'Pool key')
    for r in rows:
        need(r['topics'][:2] == [TOPICS[r['kind']],POOL], 'Foreign event')
    anchors = meta['primary']['anchors']
    need(anchors[0] == dict(block=FIRST,hash=init['block_hash'],time=init['time']) and
         anchors[1]['block'] == LAST and rows[-1]['time'] <= anchors[1]['time'], 'Endpoint anchors')
    last = next(r for r in reversed(rows) if r['kind']=='swap')
    need(meta['secondary']['anchor'] == dict(block=LAST_SWAP,hash=last['block_hash'],time=STOP)
         and (last['block'],last['time']) == (LAST_SWAP,STOP), 'Last swap anchor')
    actual = {(r['block'],r['time'],r['block_hash']) for r in rows}
    samples = meta['primary']['samples']
    need(len(samples)==16 and len({h['block'] for h in samples})==16 and
         all((h['block'],h['time'],h['hash']) in actual for h in samples), 'Header samples')
    prev=(-1,-1)
    old=0
    for block,index,t,s,L in marks:
        need((block,index)>prev and 65_000_000<=block<=LAST_SWAP and old<=t<=STOP and
             0<s<1<<160 and 0<=L<1<<128, 'Bad observer mark')
        prev,old=(block,index),t
    # Field-by-field overlap with the original October archive, normalized without RPC formatting.
    window=[r for r in rows if r['kind']=='swap' and 99566672<=r['block']<=102053679]
    liq=[r for r in rows if r['kind']=='modify' and r['block']<=102053679]
    need(len(window)==406 and digest(window)=='29ef86faf5e35fce70064f7efe76fc1fb3c03a65dfd4d35ec499507a73d5da47'
         and len(liq)==108 and digest(liq)=='5539e210cd3fcec56eb563f203d634b9ca6612929c6e364960254f8b6a0e3082',
         'October overlap')
    need(meta['events_sha256']==digest(rows) and meta['marks_sha256']==digest(marks),'History digest')


def store(folder, label, rows):
    items=[]
    size=SLICE[label]
    for i in range(0,len(rows),size):
        data=raw(rows[i:i+size])
        name=f'{label}-{i//size:02}.json.gz'
        body=gzip.compress(data,mtime=0)
        need(len(body)<=1024**2,'Archive size')
        with (folder/name).open('xb') as f:
            f.write(body)
        items.append(dict(name=name,count=len(rows[i:i+size]),sha256=sha256(body).hexdigest()))
    return items


def unpack(folder, files, label):
    need(1<=len(files)<=40, 'Archive count')
    result=[]
    for i,item in enumerate(files):
        name=f'{label}-{i:02}.json.gz'
        p=folder/name
        need(item['name']==name and p.stat().st_size<=1024**2 and
             sha256(p.read_bytes()).hexdigest()==item['sha256'], 'Archive fingerprint')
        with gzip.open(p,'rb') as src:
            buf=src.read(4*1024**2+1)
        need(len(buf)<=4*1024**2,'Expanded size')
        group=json.loads(buf,object_pairs_hook=unique)
        need(len(group)==item['count']<=SLICE[label],'Event group size')
        result.extend(group)
    return result


def read_history(folder=FOLDER):
    meta=load_file(folder/'HISTORY.json')
    rows=unpack(folder,meta['pool_logs'],'pool')
    marks=unpack(folder,meta['observer_marks'],'marks')
    verify(rows,marks,meta)
    return rows,marks,meta


def pack(primary,secondary):
    groups=[]
    for i,folder in enumerate((primary,secondary)):
        parts=sorted(folder.glob('[0-9]*.json'),key=lambda f:int(f.stem))
        groups.append([load_file(p) for p in parts])
    rows=check_slices(groups[0],False)
    marks=check_slices(groups[1],True)
    meta=dict(primary=load_file(primary/'complete.json'),secondary=load_file(secondary/'complete.json'),
              pool=POOL,observer=OBSERVER,events_sha256=digest(rows),marks_sha256=digest(marks),
              official_times_unavailable=sum(s['official_missing_times'] for s in groups[0]),
              primary_groups=[[p['first'],p['last'],len(p['rows']),p['hashes']] for p in groups[0]],
              description='Full normalized primary logs. Observer columns block, logIndex, timestamp, sqrtPriceX96, active L at swap only. Request/byte totals describe final invocation, excluding reused slices.')
    verify(rows,marks,meta)
    FOLDER.mkdir(exist_ok=False)
    meta.update(pool_logs=store(FOLDER,'pool',rows),observer_marks=store(FOLDER,'marks',marks))
    (FOLDER/'HISTORY.json').write_bytes(json.dumps(meta,indent=2,sort_keys=True).encode()+b'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--pack',nargs=2)
    args=cli.parse_args()
    if args.pack:
        need(all(re.fullmatch('cache-serial-zzz-history-[0-9]{1,3}',p) for p in args.pack),'Cache path')
        pack(*(ROOT/p for p in args.pack))
    events,observations,_=read_history()
    print(len(events),'pool events and',len(observations),'cross-market observations verified')
