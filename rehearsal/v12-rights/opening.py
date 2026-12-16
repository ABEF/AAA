"""Reconstruct the first activation onward from archived synthetic V12 receipts.

All monetary inputs start at zero. Issued shares and collected gross amounts are
facts to check distribution against. The lazy Rewards tree is only an output.
No RPC, setup calls, deployment, signer or journal is used in this replay.
"""
from pathlib import Path
import hashlib
import json
import mmap
import sys
import argparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-lp-oracle'))
from oracle import (Portfolio, Ledger, N, SIZE, STAGES, MERGED, STAMP, screen,
                    key, word, need, merge, number, hash_rows, record, digest)

DUMP = '558f7e99a464a0878562bc67ba2e8528dd232917265c8917ee16a3adc5928fb3'
TRAIL = '0213b07ab343537d28948e77ef8202d26ba3c7a289c1c59f20f21bc51781c7f1'
REPLACE = digest(b'Rebalanced(uint256,uint256,uint256,uint160)')
TRANSFER = digest(b'Transfer(address,address,uint256)')


def receipts(folder):
    # The reviewed fixture has one successful transaction per block. Anvil's
    # transaction array is not chronological. Do not retain its 1.5 GB traces.
    trail = folder/'private-progress.jsonl'
    need(screen.lab.sha(trail)==TRAIL,'Different transaction sequence')
    ordered = [json.loads(row)[2:] for row in trail.read_bytes().splitlines()]
    need(len(ordered)==len({r[0] for r in ordered})==1320,'Duplicate transaction')
    table = {}
    with (folder/'node/private.json').open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        need(hashlib.sha256(mm).hexdigest()==DUMP,'Unknown Anvil capture')
        offset = mm.find(b'],"transactions":')
        need(offset>0,'Missing transactions')
        end = mm.rfind(b'}],"historical_states":null}')
        for _ in ordered:
            i = mm.find(b'"transaction_hash":',offset)
            j = mm.find(b'"receipt":',i)
            k = mm.find(b'},{"info":',j)
            if k<0:
                k=end
            need(offset<i<j<k<=end and k-j<2**20,'Transaction format')
            tx = json.loads(mm[i+19:i+87])
            row = json.loads(b'{'+mm[j:k+1])
            block = row['block_number']
            receipt = row['receipt']
            need(1<=block<=len(ordered) and block not in table and number(receipt['status'])==1 and
                 ordered[block-1]==[tx,receipt['status'],receipt['cumulativeGasUsed']],'Receipt identity')
            table[block] = receipt['logs']
            offset=k+1
        need(offset==end+1,'Incomplete transaction inventory')
    return [table[n+1] for n in range(len(ordered))]


def empty(ctx):
    p=Portfolio(ctx,None)
    p.quantities=[[0]*N for _ in range(2)]
    p.dust,p.compound,p.burn=[0,0],[0,0],[0,0]
    p.bucket=None
    phases={}
    for n in range(1,SIZE):
        length=SIZE>>(n.bit_length()-1)
        start=n*length-SIZE
        phases[start,start+length]=0
    p.books={(b,c):Ledger([0]*N,phases.copy()) for b in (0,1) for c in (0,1)}
    return p


def reconstruct(ctx,accounts,transactions):
    p=empty(ctx)
    owners={}
    activated=[]
    gross=[0,0]
    for block,logs in enumerate(transactions,1):
        replacement=False
        for index,log in enumerate(logs):
            log['index']=hex(index)
            topic=log['topics'][0]
            role=log['address']
            if role==p.roles['nft'] and topic==TRANSFER:
                sender,recipient,nft=map(number,log['topics'][1:])
                need(owners.get(nft,0)==sender and recipient and nft in p.ids,'Mint owner or transfer')
                owners[nft]=recipient
            if role!=p.roles['vault']:
                continue
            replacement |= topic==REPLACE
            name=p.topics.get((role,topic),('',))[0]
            if name=='SharesAdded':
                nft,bucket=map(number,log['topics'][1:])
                need(nft in owners and nft not in activated and bucket,'Unknown deposit')
                activated.append(nft)
                if p.bucket is None:
                    p.bucket=bucket
            elif name=='FeesCollected':
                for i in range(2):
                    gross[i]+=int(log['data'][2+64*i:66+64*i],16)
        p.replay(dict(action='replace' if replacement else 'history',elapsed=0,logs=logs))
    p.incumbent=owners[p.ids[0]]
    need(activated==p.ids[:999][::-1] and len(owners)==1000 and
         all(owners[id_]==word(accounts[p.roles['nft']]['storage'],2,id_) for id_ in p.ids),
         'Opening owners or activation order')
    # compare() records only len(ids). The two-leg count is from the pinned
    # population's earlier custody review, not a reconstruction of pool ticks.
    p.compare(accounts,dict(active=999,stamp=STAMP,positions=[dict(ids=('main','secondary'))]),'before merge')
    for coin,amount in enumerate(gross):
        need(amount==sum(sum(p.books[book,coin].balances) for book in (0,1))+
             p.compound[coin]+p.burn[coin]+p.dust[coin]+p.released[coin],'Opening conservation')
    return p,gross


def check(args):
    ctx,_,_,accounts=screen.state(args)
    p,gross=reconstruct(ctx,accounts,receipts(args.population))
    origin=p.history[-1]
    result=dict(opening=origin,gross_eth_zzz_raw=list(map(str,gross)),opening_events=dict(p.counts))
    print('Opening matched',p.next,flush=True)
    prior=[]
    # This pinned two-to-one change had no fee credits. Verify all financial
    # outcomes, including the release of existing compound, before continuing.
    for i,stage in enumerate(STAGES):
        folder=args.extension if stage=='reopened' else args.cohort
        snap=screen.load(folder/f'private-{stage}.json',STAGES[stage])
        rows=snap['events']
        need(rows[:len(prior)]==prior and snap['stamp']>=STAMP,'Non-contiguous history')
        if not i:
            need(not rows and snap['overlay']==screen.load(Path('cache-lifecycle-timing-1/private-merged.json'),MERGED),
                 'Unreviewed merge')
            for coin in (0,1):
                p.released[coin]+=p.compound[coin]
                p.compound[coin]=0
        for tx in rows[len(prior):]:
            p.replay(tx)
        need(p.elapsed==snap['stamp']-STAMP,'Timeline drift')
        p.compare(merge(accounts,snap['overlay']),snap,stage)
        prior=rows
    need(p.next==1420 and p.counts['CollectiveWeightSynchronized']==N and len(p.paid)==2 and
         p.counts['SharesAdded']==1001,'Incomplete lifecycle')
    result.update(graph_sha256=screen.GRAPH_SHA,receipts_sha256=DUMP,trail_sha256=TRAIL,initial_credits=0,
                  receipt_count=1320,continuation_actions=len(prior),continuation_snapshots=STAGES,
                  checkpoints=p.history[1:],events=dict(p.counts),paid=p.paid,
                  limits=['One guarded bucket. Gross LP collections and issued shares are inputs.',
                          'The merge uses a pinned projected state. Later transitions use retained trace events.',
                          'No provider or market qualification. New conversions run on a separate continuation.'],
                  submitted=0,production_approved=False)
    record(args.output,result)
    print('All checkpoints matched',p.next,len(p.history))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ('population','cache','cohort','extension','output'):
        cli.add_argument('--'+field,required=True,type=Path)
    check(cli.parse_args())
