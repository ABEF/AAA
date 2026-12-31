from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from four import cli, project_at, resume, checkpoint, STAMP, DAY, crosses, prices
from ledger4 import Ledger4, FUND, transfer, partial, royalty

args=cli()
with project_at(args,resume(args.prefix,'fund3',FUND),'before') as s:
    Ledger4(s).check('funded')
    s.pool=s.book['primary']
    s.advance(7*DAY+37)
    transfer(s,2,s.other)
    transfer(s,5,s.other)
    transfer(s,33,s.other)
    partial(s,2,0)
    partial(s,33,1)
    royalty(s,1009)
    crosses(s)
    prices(s,s.spot())
    Ledger4(s).check('before exit')
    checkpoint(s,'live')
