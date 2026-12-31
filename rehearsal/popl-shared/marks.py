"""Reprice retained synthetic cuts in memory. Never alter source frames or their clocks."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, need, sha

INPUTS = [
    ('read2/private-4.json','9e39d2fa99bf411880b2d94abd27955642c39909733abb8fd73584b6ad0eac3b'),
    ('reorg2/private-a.json','598b9a943dfd77f657c5643737096e0a49ccb79136a438ae91fe37e3c6baac28'),
    ('reorg2/private-b.json','27067b51487c355ba5fead718bd581f803d5a0729bbe50f2a461a7b462d6cc0b'),
]


def build(view, label, quote):
    from frontend_api.earnings_prices import value_report
    rows = deepcopy(view['paths'])
    protocol = rows['/v1/protocol']
    protocol['fixed_block_card_profile'] = 1
    descriptors = {r['address']:SimpleNamespace(**r) for r in view['pins']['assets']}
    prices = {k:dict(available=quote[v.symbol] is not None,usd_per_token_18=quote[v.symbol],
                     reason=None if quote[v.symbol] else 'price_not_configured') for k,v in descriptors.items()}
    for path in list(rows):
        if '/aggregate/' in path:
            value_report(rows[path]['earnings'],descriptors,prices)
        elif '/nfts/' in path and '/earnings/' not in path:
            card = rows.pop(path)
            earnings = rows.pop(path.replace('/at/','/earnings/at/'))
            need(card['owner']==earnings['owner']==view['owner'] and card['token_id']==earnings['token_id']
                 and card['lifecycle']==earnings['lifecycle'],'Incoherent source')
            card['card_earnings'] = value_report(earnings,descriptors,prices)
            rows[path.replace('/at/','/card/at/')] = card
    need(len(rows)==3+len(view['items']),'Unexpected path')
    return dict(pins=view['pins'],owner=view['owner'],paths=rows,stamp=view['stamp'],name=label,prices=quote)


def main(root,first,second,out):
    admit(root)
    need(sha(root/'frontend_api/earnings_prices.py')==sha(HERE.parents[1]/'frontend_api/earnings_prices.py'),
         'Price module differs')
    frames = []
    for (name,pin),folder in zip(INPUTS,[first,second,second],strict=True):
        data = (folder/name).read_bytes()
        need(hashlib.sha256(data).hexdigest()==pin,'Unknown capture')
        frames.append(json.loads(data))
    need(len({x['owner'] for x in frames})==1,'Not the same wallet')
    small = dict(ETH=str(2000*10**18), ZZZ='2800000000000001', T0=str(10**18))
    high = dict(ETH=str(3050*10**18), ZZZ='8300000000000000', T0=str(55*10**18))
    cases = [('start',0,small),('LP payment',1,high),('royalty payment',2,high),
             ('ZZZ unavailable',2,dict(high,ZZZ=None)),('T0 unavailable',2,dict(high,T0=None)),
             ('recovered',2,small)]
    data=[build(frames[i],label,quote) for label,i,quote in cases]
    with out.open('x') as stream:
        json.dump(data,stream)


if __name__=='__main__':
    main(*(Path(x).resolve() for x in sys.argv[1:]))
