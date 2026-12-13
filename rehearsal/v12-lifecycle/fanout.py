"""Isolated owner fan-out from the pinned 1,000th activation and ZZZ growth."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gzip
import json
from contextlib import contextmanager
from session import screen, record, hash_rows, need, rights, number, address, project, GAS, GAS_FILE
from audit import merge
from bindings import sha


def proof(folder, label):
    rows = screen.load(GAS_FILE,GAS)['cases']
    item, = [r for r in rows if r['name']==label]
    with gzip.open(folder/('private-'+label+'.gz'),'rb') as f:
        raw = f.read(32<<20)
        need(not f.read(1) and sha(raw)==item['capture_sha256'],'Unreviewed predecessor')
    return json.loads(raw)


def predecessor(s, folder):
    act, grow = [proof(folder,name) for name in ('opening-ETH','growth-ZZZ')]
    need(act['before']=={} and act['after']==grow['before'] and
         not act['calls'].get('error') and not grow['calls'].get('error'),'Predecessor branch')
    s.state = grow['after']
    s.group = s.get('vault','group(uint256)',s.bucket)
    need(s.group[:2]==[s.pool,s.main] and s.one('royalties','activationCount()')==1000,'Grown main')
    return merge(s.accounts,s.state)


def owners(s):
    targets = [address(0xaa1000+i) for i in range(1000)]
    need(not set(s.accounts).intersection(targets),'Fresh owner addresses')
    return targets


def fanout(s,folder):
    current = predecessor(s,folder)
    holders = rights.check(current,s.ctx,1000)
    targets = owners(s)
    nft = s.a['nft']
    for i,(id_,who) in enumerate(zip(s.ids,targets,strict=True)):
        owner = s.gov if i<999 else s.other
        tx = s.tx(owner,'nft','transferFrom(address,address,uint256)',number(owner),number(who),id_,gas=500000)
        diff = s.trace(tx,True)
        need(set(diff['post']) <= {owner,nft} and set(diff['post'][nft])=={'storage'} and
             set(diff['post'].get(owner,{})) <= {'nonce'},'Transfer effect')
        s.state = project(s.node,s.state,diff)
        slots = s.state[nft]['stateDiff']
        need(rights._get(slots,2,id_)==number(who) and rights._get(slots,3,number(who))==1 and
             rights._get(slots,3,number(owner))==max(0,998-i),'Transfer or count')
        if (i+1)%200==0:
            print('Transfers checked',i+1,flush=True)
    s.results['transfers'] = dict(count=1000, distinct=len(set(targets)),prior=holders['rights_sha256'],
                                  post=hash_rows(s.state))
    record(s.folder/'private-fanout.json',s.state)


@contextmanager
def restart(s, genesis, label):
    # Re-materialize the exact accumulated diff when the next set of simulation
    # bodies would otherwise exceed the existing 512 KiB request bound.
    before = s.node,s.accounts,s.state
    accounts = merge(s.accounts,s.state)
    alloc = {k:{**row,'nonce':hex(row['nonce'])} for k,row in accounts.items()}
    snapshot = s.folder/('private-'+label+'.json')
    stamp = number(s.head['timestamp'])
    record(snapshot,dict(genesis,alloc=alloc,timestamp=hex(stamp),baseFeePerGas='0x7'))
    with screen.lab.Lab(s.node.binary,snapshot,s.folder/label,stamp) as node:
        node.reconstruct=False
        s.node,s.accounts,s.state = node,accounts,{}
        head = node.head()
        try:
            need(number(head['timestamp'])==stamp and s.one('nft','mintedCount()')==1000 and
                 s.one('membership','totalEligible()')==1000,'Reload lifecycle')
            yield
            need(node.head()==head,'Call-only reload head drift')
        finally:
            s.node,s.accounts,s.state = before


if __name__=='__main__':
    from session import run
    with run() as s:
        fanout(s,Path('cache-guard-graph-measured-003'))
