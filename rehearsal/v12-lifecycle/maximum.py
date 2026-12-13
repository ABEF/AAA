"""Close and allocate after a real guarded increase and 1,000 distinct simulated transfers."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json
from session import run, need, number, screen, record
from fanout import restart, owners
from terminal import close, allocate

FANOUT = '8f629a5bdfaec99b56eb5ea1cf37a273e44df1bf559a28e67bdf0cc93fa7cfad'


def generated(s):
    return json.loads(
        (s.folder/'private-current.json').read_bytes())


def start(s, genesis):
    s.state = screen.load(Path('cache-lifecycle-fanout-1/private-fanout.json'),FANOUT)
    with restart(s, genesis, 'grown'):
        s.group = s.get('vault','group(uint256)',s.bucket)
        need(s.group[:2]==[s.pool,s.main] and s.one('liquidity','secondaryId(uint256)',s.main)==s.residual,
             'Changed custody')
        for id_,who in zip(s.ids,owners(s),strict=True):
            need(s.one('nft','ownerOf(uint256)',id_)==number(who),'Holder mismatch')
        total,totals = close(s)
        rows = allocate(s,total,totals,1000)
        record(s.folder/'private-ready.json',dict(overlay=s.state,ordered=[rows[i] for i in s.ids],
                                                  totals=totals,header=s.node.head()['hash']))
        s.results['ready_sha256'] = screen.sha((s.folder/'private-ready.json').read_bytes())


if __name__=='__main__':
    with run() as s:
        start(s,generated(s))
