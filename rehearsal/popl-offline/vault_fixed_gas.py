"""Exercise the new bytecode at the reference's exact top-level allowance."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_pair import laboratory, screen, need, normalized, effects, number, hash_rows


def exact_limit(s):
    for name in screen.GAS:
        row,item = s.captures[name]
        old = item['calls']
        limit = row['padded']
        tx = dict(item['tx'],gas=hex(limit))
        new,diff = s.traces(tx,s.variant(item['before']))
        need(old['gas']==new['gas'] and not new.get('error') and
             normalized(new)==normalized(old),'Execution at original allowance '+name)
        delta = effects(diff,s.vault,s.new)
        need(delta==effects(item['diff'],s.vault,s.old),'State at original allowance '+name)
        s.results[name] = dict(limit=limit,trace_gas=number(new['gasUsed']),
                               calls_sha256=hash_rows(normalized(new)),effects_sha256=hash_rows(delta))


if __name__=='__main__':
    with laboratory() as pair:
        exact_limit(pair)
