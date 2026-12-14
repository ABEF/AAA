"""Independent eager, integer-only oracle for a guarded, single-bucket LP cohort.

The implementation under review stores lazy pending amounts and two-part
phases. Here a credit is assigned immediately to ALL leaves by interval sums,
using one unbounded numerator per interval. At fixed W the numerator modulo QW
makes sequential credits equivalent to one combined credit. A change to W
rescales this numerator only after every earlier unit has been assigned.

Seed only from the reviewed pre-scenario book. All later credits come from
actual Vault receipts, never from Rewards' observed allocations. Compare against
stored pending, phases and individual/collective getters as separate witnesses.
"""
from collections import Counter
from itertools import accumulate
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-continuity'))
from series import Sequence, record, STAMP, MERGED, rights, screen, need, merge, number, hash_rows
from measure import digest

N, SIZE, Q = 1000, 1024, 1 << 128
key, word = rights._key, rights._get


def weights(slots, ids):
    shares = [word(slots('vault'),4,i) for i in ids]
    members = [word(slots('membership'),0,i) for i in ids]
    need(all(m==int(s>0) for m,s in zip(members,shares,strict=True)), 'Membership/shares')
    return [shares,members]


class Ledger:
    """One tree domain, one asset. No lazy settlement or materialized claim path."""
    def __init__(self, balances, phase):
        self.balances = balances
        self.phase = phase

    def credit(self, quantities, units):
        if not units:
            return
        totals = list(accumulate(quantities+[0]*(SIZE-N),initial=0))
        before = sum(self.balances)

        def grant(start, end, amount):
            if not amount:
                return
            total = totals[end]-totals[start]
            need(total>0, 'Credit to empty interval')
            if end-start==1:
                self.balances[start] += amount
                return
            middle = (start+end)//2
            numerator = amount*(totals[middle]-totals[start])*Q+self.phase[start,end]
            first,self.phase[start,end] = divmod(numerator,total*Q)
            grant(start,middle,first)
            grant(middle,end,amount-first)

        grant(0,SIZE,units)
        need(sum(self.balances) == before+units,'Credit conservation')

    def raise_weight(self, quantities, index, added):
        need(added>0, 'Monotonic activation or growth')
        for (start,end), prior in self.phase.items():
            if start<=index<end:
                old=sum(quantities[start:end])
                if old:
                    self.phase[start,end] = prior*(old+added)//old
                else:
                    # In this monotonically growing fixture an empty interval
                    # has never earned. A removal/re-admission needs its own case.
                    need(prior==0,'Unexpected old phase in previously empty node')


def flatten(slots, quantities, tree, coin):
    """Expand actual storage independently, level by level from the root.

    Test pending and phase equivalence including siblings. Never write these
    state-derived expected amounts back to an already-running oracle.
    """
    branch = [0]*SIZE + quantities + [0]*(SIZE-N)
    for n in range(SIZE-1,0,-1):
        branch[n] = branch[2*n]+branch[2*n+1]
    need(all(word(slots,tree,n)==branch[n] for n in range(1,2*SIZE)), 'Actual allocation weights')
    book = tree+1+3*coin
    due = [0]+[word(slots,book,n) for n in range(1,2*SIZE)]
    outstanding = word(slots,book+2)
    need(sum(due)==outstanding, 'Unbacked pending amount')
    phases = {}
    for n in range(1,SIZE):
        carry = key(n,book+1)
        packed = word(slots,carry)
        hi, low = packed%(Q), packed//Q
        wide = word(slots,carry+1)
        if low==Q-1:
            need(wide>=Q-1,'Noncanonical wide carry')
            low = wide
        else:
            need(not wide,'Stale wide carry')
        w = branch[n]
        length = SIZE>>(n.bit_length()-1)
        start = (n*length)-SIZE
        if w==0:
            need(not (due[n] or hi or low),'Empty subtree received value')
            left = remainder = 0
        else:
            need(low<w,'Carry domain')
            integral, fraction = divmod(due[n]*branch[2*n],w)
            carry_unit, remainder = divmod((hi*w+low)+fraction*Q,Q*w)
            left = integral+carry_unit
        phases[start,start+length] = remainder
        due[2*n] += left
        due[2*n+1] += due[n]-left
    need(sum(due[SIZE:SIZE+N])==outstanding and not any(due[SIZE+N:]), 'Unassigned or unused leaves')
    return Ledger(due[SIZE:SIZE+N], phases)


EVENTS = [
    ('vault','FeesCollected',1,3), ('vault','SharesAdded',2,4),
    ('fees','FeesAllocated',2,4), ('fees','MembershipDustSettled',2,3),
    ('rewards','Claimed',3,4), ('rewards','PoolRewardsCredited',2,4),
    ('rewards','ShareWeightSynchronized',2,6), ('rewards','CollectiveWeightSynchronized',1,5)
]


def topics(roles):
    table={}
    for role, name, indexed, total in EVENTS:
        types = ['uint256']*total
        if role=='fees' or name=='PoolRewardsCredited':
            types[1]='address'
        if name=='Claimed':
            types[1:3]=['address','address']
        event = name+'('+','.join(types)+')'
        table[roles[role],digest(event.encode())] = (name,indexed,total)
    return table


def logs(rows, table, roles):
    result=[]
    prev=-1
    for log in rows:
        sender = log['address']
        parts = log['topics']
        index = number(log['index'])
        need(index>prev, 'Unordered log')
        prev = index
        match = table.get((sender,parts[0]))
        if match is None:
            need(sender not in (roles['fees'],roles['rewards']), 'Outside LP model')
            continue
        name, indexed, total = match
        data = log['data']
        need(len(parts)==indexed+1 and all(len(p)==66 for p in parts)
             and len(data)==2+64*(total-indexed) and data.startswith('0x'), 'Malformed event')
        values = [number(p) for p in parts[1:]]+[number(data[i:i+64]) for i in range(2,len(data),64)]
        result.append((name,*values))
    return result


class Portfolio:
    def __init__(self, ctx, scope):
        self.ids = ctx['ids']
        self.entrant = number(ctx['extra']['entrant'])
        self.incumbent = None
        self.roles = ctx['contracts']
        self.topics = topics(self.roles)
        self.assets = [0,number(self.roles['zzz'])]
        self.counts = Counter()
        self.paid = []
        self.released = [0,0]
        self.elapsed = 0
        self.origin = scope
        self.next = 0
        self.history = []
        self.books = None

    def rows(self):
        return [[[self.books[book,coin].balances[i] for book in (0,1)] for coin in (0,1)] for i in range(N)]

    def compare(self, accounts, witness, label):
        def storage(k):
            return accounts[self.roles[k]]['storage']
        vault, fees, rewards = storage('vault'), storage('fees'), storage('rewards')
        bucket = word(vault,key(9))
        need(bucket and word(vault,9)==1 and len(set(self.ids))==N, 'One population')
        quantities = weights(storage,self.ids)
        need(sum(quantities[0])==word(vault,6,bucket) and
             sum(quantities[1])==word(storage('membership'),1)==witness['active'], 'Supply proof')
        actual = {(b,c):flatten(rewards,quantities[b],tree,c)
                  for b,tree in enumerate((key(bucket,5),6)) for c in (0,1)}
        dust = [word(fees,key(bucket,1),t) for t in self.assets]
        compound = [word(fees,key(bucket,2),t) for t in self.assets]
        burn = [word(fees,3,t) for t in self.assets]
        if self.books is None:
            need(label=='start' and not witness['events'] and witness['overlay']==self.origin
                 and witness['stamp']==STAMP and sum(quantities[1])==999, 'Different start')
            self.bucket, self.quantities, self.books = bucket, quantities, actual
            self.incumbent=word(storage('nft'),2,self.ids[0])
            self.dust,self.compound,self.burn = dust,compound,burn
        need(self.bucket==bucket and self.quantities==quantities, 'Share or membership drift')
        need((dust,compound,burn)==(self.dust,self.compound,self.burn), 'Wrong reserve movement')
        for k,observed in actual.items():
            want=self.books[k]
            need(want.balances==observed.balances, 'Individual or collective leaf mismatch '+label)
            need(want.phase==observed.phase, 'Incorrect next carry '+label)
        for c,token in enumerate(self.assets):
            need(0<=dust[c]<20 and word(fees,4,token)==dust[c]+compound[c]+burn[c], 'Fee accounting')
            need(not word(rewards,4,token) and not word(rewards,15,token)
                 and word(rewards,3,token)==sum(sum(self.books[b,c].balances) for b in (0,1)),
                 'LP liability, orphan or direct credit')
        self.history.append(dict(stage=label,actions=self.next,elapsed=witness['stamp']-STAMP,
                     active=witness['active'],positions=len(witness['positions'][-1]['ids']),
                     components_sha256=hash_rows(self.rows()), dust=dust[:], burn=list(map(str,burn)),
                     compound=list(map(str,compound)),
                     phase_sha256=hash_rows([sorted(b.phase.items()) for b in actual.values()])))

    def allocate(self, events, coin, own, shared):
        if not (own or shared):
            return
        self.books[0,coin].credit(self.quantities[0],own)
        self.books[1,coin].credit(self.quantities[1],shared)
        events.append(('PoolRewardsCredited',self.bucket,self.assets[coin],own,shared))

    def flush(self, events):
        for c,token in enumerate(self.assets):
            count = self.dust[c]
            if count:
                self.allocate(events,c,count,0)
                events.append(('MembershipDustSettled',self.bucket,token,count))
                self.dust[c]=0

    def receipt(self, events, amounts):
        for c,value in enumerate(amounts):
            if not value:
                continue
            units,self.dust[c] = divmod(value+self.dust[c],20)
            self.compound[c]+=units
            self.burn[c]+=units
            self.allocate(events,c,16*units,2*units)
            events.append(('FeesAllocated',self.bucket,self.assets[c],units*20,self.dust[c]))

    def raise_weight(self, kind, i, amount):
        for c in (0,1):
            self.books[kind,c].raise_weight(self.quantities[kind],i,amount)
        self.quantities[kind][i]+=amount

    def replay(self, transaction):
        actual = logs(transaction['logs'],self.topics,self.roles)
        self.next+=1
        elapsed = transaction['elapsed']
        need(elapsed>=self.elapsed, 'Time reversed')
        self.elapsed = elapsed
        if not actual:
            return
        derived=[]
        entry = any(r[0]=='SharesAdded' for r in actual)
        if entry:
            self.flush(derived)
        for row in actual:
            kind = row[0]
            if kind=='FeesCollected':
                _,bucket,eth,zzz=row
                need(bucket==self.bucket,'Wrong harvest domain')
                self.receipt(derived,(eth,zzz))
                derived.append(row)
                if entry:
                    self.flush(derived)
                if entry or transaction['action']=='replace':
                    for c in (0,1):
                        self.released[c]+=self.compound[c]
                        self.compound[c]=0
            elif kind=='SharesAdded':
                _,nft,bucket,issued,net=row
                i=self.ids.index(nft)
                old=self.quantities[0][i]
                need(bucket==self.bucket and issued and net and self.dust==[0,0], 'Entry barrier')
                self.raise_weight(0,i,issued)
                derived.append(('ShareWeightSynchronized',nft,bucket,i+1,old,old+issued,sum(self.quantities[0])))
                if not old:
                    need(all(book.balances[i]==0 for book in self.books.values()), 'Past fee capture')
                    self.raise_weight(1,i,1)
                    derived.append(('CollectiveWeightSynchronized',nft,i+1,0,1,sum(self.quantities[1])))
                derived.append(row)
            elif kind=='Claimed':
                _,nft,token,recipient,amount=row
                i,c = self.ids.index(nft),self.assets.index(token)
                need(i==0 and recipient==(self.entrant if c==0 else self.incumbent), 'Wrong payout recipient')
                balances = [self.books[b,c].balances for b in (0,1)]
                personal,shared = (ledger[i] for ledger in balances)
                derived.append(('Claimed',nft,token,recipient,personal+shared))
                if amount:
                    self.paid.append(dict(ordinal=i+1,currency=('ETH','ZZZ')[c],
                                          individual=str(personal),collective=str(shared)))
                for ledger in balances:
                    ledger[i]=0
        need(derived==actual,'Allocation event sequence mismatch at '+str(self.next))
        self.counts.update(x[0] for x in derived)


STAGES = {
    'start':'12a4dcac6eb11b4c8654e3ab2c01d0c127439bf0f9162506a9ed5185a1501661',
    'activated':'012c4bf3c30a623763e976d21f0ede4074d9c6082fd92baea4f0febff5a192ee',
    'dual':'86ad0351fbcd5acccaacc6be020ec25902ffa3cfceff779c2466cfc244ed614e',
    'paid':'329cac505043e70df3256782d71c9e9c9c1a09c272bfa41209ccbda3bb24a456',
    'growth':'8f5b496cbb299bcbad7a71b86a63f51b576f5dd496a7e6078abab20b35d96a59',
    'merged':'fd6599c5783725faeac4649023364bfa5f91a926b761a3ab53297a2dc2534dfb',
    'final':'51f5daea67ebb0013ef56c6a9265176fc3b79cab731fc3e0a2df2a5979b7246c',
    'reopened':'2e21beeb875ade03d14f2d2cce2a4721ddb153672b50b270920cebbab78ed060',
}


def replay(args,ctx,accounts):
    initial = screen.load(Path('cache-lifecycle-timing-1/private-merged.json'),MERGED)
    p = Portfolio(ctx,initial)
    prior = []
    for label, pin in STAGES.items():
        folder = args.extension if label=='reopened' else args.cohort
        snap = screen.load(folder/f'private-{label}.json',pin)
        need(snap['events'][:p.next]==prior and p.next==len(prior), 'Different history')
        for tx in snap['events'][p.next:]:
            p.replay(tx)
        need(p.elapsed==snap['stamp']-STAMP, 'Last event time')
        p.compare(merge(accounts,snap['overlay']),snap,label)
        prior=snap['events']
        print('Checked',label,'at',p.next,flush=True)
    need(p.counts['SharesAdded']==2 and p.counts['CollectiveWeightSynchronized']==1
         and p.counts['MembershipDustSettled']==6 and len(p.paid)==2 and p.counts['Claimed']==4
         and [stage['positions'] for stage in p.history]==[1,1,2,2,2,1,1,2], 'Unexpected lifecycle')
    return p,snap


def same(expected,observed):
    need(len(observed)==len(expected)==N and observed==expected,'Whole-unit leaf disagreement')


def controls(expected,observed):
    # All three corruptions retain total liabilities, unlike dropping a receipt.
    # Run after the real equality check so unrelated mismatches cannot pass.
    import copy
    examples = {'owner':(0,0),'collective':(1,1),'class':(1,0)}
    for label,(coin,book) in examples.items():
        changed=copy.deepcopy(observed)
        need(changed[1][coin][book]>0,'Negative control setup')
        changed[1][coin][book]-=1
        if label=='class':
            changed[1][coin][1-book]+=1
        else:
            changed[2][coin][book]+=1
        try:
            same(expected,changed)
        except ValueError as e:
            need(str(e)=='Whole-unit leaf disagreement','Unexpected control')
        else:
            raise ValueError('Escaped one-unit control')
    return list(examples)


def verify(s,p,snap):
    # One fresh, private --init process. Restore only empty block time. The
    # final state always enters eth_call as the original pinned override.
    s.stamp=STAMP
    s.advance(snap['stamp']-STAMP,False)
    s.state=snap['overlay']
    s.active=N
    head=s.node.head()
    need(s.bucket==p.bucket and tuple(snap['positions'][-1]['ids'])==s.legs_now()
         and s.full_rights()==snap['rights'], 'End identity or state drift')
    raw=s.snapshot()
    expected=p.rows()
    count=s.node.calls
    actual=[[s.get('rewards','claimableComponents(uint256,address)',nft,token)
             for token in s.legs] for nft in s.ids]
    need(s.node.calls-count==2*N,'Call count')
    same(expected,actual)
    totals=[]
    for c in (0,1):
        components=tuple(sum(row[c][b] for row in expected) for b in (0,1))
        need(components==raw[c][:2] and sum(components)==raw[c][5],'Different ETH or ZZZ outstanding')
        totals.append(list(map(str,components)))
    need(s.node.head()==head and not s.node.reconstruct,'Header changed during verification')
    return dict(calls=N*2,returned_whole_units=N*4,expected_sha256=hash_rows(expected),
                actual_sha256=hash_rows(actual),input_state_sha256=hash_rows(s.state),
                actions_sha256=hash_rows(snap['events']),ordinal_rows=N,coin_order=['ETH','ZZZ'],
                component_order=['individual','collective'],outstanding=totals,
                negative_controls_rejected=controls(expected,actual),source_anchor=s.head['hash'],
                final_day=(s.stamp-STAMP)//86400)


def main():
    parser=screen.parser()
    parser.add_argument('--cohort',type=Path,required=True)
    parser.add_argument('--extension',type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    p,snapshot=replay(args,ctx,accounts)
    with owned as node:
        s=Sequence(node,ctx,info,accounts,args.output)
        result=verify(s,p,snapshot)
    need(owned.child.poll() is not None, 'Unclosed child')
    record(args.output/'INDEX.json',dict(profile='guarded-fixed-artwork-review-20261213',
        graph_sha256=screen.GRAPH_SHA, root_accounts_sha256=screen.ACCOUNTS, starting_merge_sha256=MERGED,
        snapshots_sha256=STAGES, stages=p.history, events=dict(p.counts), lp_payouts=p.paid,
        released_compound_eth_zzz=list(map(str,p.released)), evm=result, owned_child_stopped=True,
        script_sha256=screen.lab.sha(Path(__file__)), new_transactions=0,deployment=False,sealing=False,
        production_approved=False, independent_audit=False,
        scope=['Single-bucket controlled V12 case. Exact starting pending and carry trusted at 999 activations. Opening history is not replayed.',
               'Reuses successful synthetic call logs and eight pinned account projections. Failed attempts, token transfer deltas and NFT ownership are separately qualified in the cohort rehearsal.',
               'Gross Vault receipts and net share issues are model inputs. No direct conversions or other buckets. Claims use the specific planned ownership sequence.',
               'Every leaf and resulting phase checked against raw projected storage. Both final assets also checked via individual read-only contract calls.',
               'No live chain, market or workload qualification. Replay needs matching private inputs and pinned local Anvil.']))
    print('Matched',result['returned_whole_units'],'exact returned components',flush=True)


if __name__=='__main__':
    main()
