"""Resume the exact aged prefix, paid claims, full-width recovery and growth."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from aging import (Aging, STAMP, DAY, screen, need, rights, merge, number, hash_rows,
                   walk, components, contribute, RECEIPT)

PREFIX = '1c9554bf12fbe8591a60931d38540da5452ba43c156f7296b0921940f5e18679'
OLD = 2**240 + 37
SECOND = 3107


def restore(s, path):
    snap = screen.load(path,PREFIX)
    s.advance(snap['stamp']-STAMP,False)
    s.state,s.active,s.results = snap['overlay'],snap['active'],snap['results']
    s.costs,s.entries,s.series = snap['costs'],snap['entries'],snap['positions']
    s.maintenance,s.rejections = snap['upkeep'],snap['refusals']
    s.last_rights = s.full_rights()
    need(s.last_rights==snap['rights'] and s.active==1000 and
         s.legs_now()==s.current==tuple(s.series[-1]['ids']) and s.spot()==int(s.series[-1]['sqrt_x96'])
         and s.stamp==STAMP+180*DAY and s.snapshot()[0][4]==s.snapshot()[1][4]==0,
         'Aged checkpoint or LP entry barrier')
    s.origin.update(prefix_sha256=PREFIX,prior_cost_rows=len(s.costs),calls_scope='Resumed instance only')


def trade_owner(s, token, sender, new):
    claims = components(s,token)
    s.step('transfer NFT',s.tx(sender,'nft','transferFrom(address,address,uint256)',
                              number(sender),number(new),token))
    need(s.one('nft','ownerOf(uint256)',token)==number(new) and components(s,token)==claims,
         'Transferred NFT lost LP rights')


def batch(s, token, holder, items):
    args = [v for asset,r in items for v in (token,asset,r)]
    return s.tx(holder,'claim_router','claimBatch((uint256,address,bool)[])',
                32,len(items),*args,gas=12_000_000)


def refused_batch(s, token):
    # First LP subclaim must succeed internally before the faulted currency
    # fails. No earlier transfer, debit or reserve change may survive.
    tx = batch(s,token,s.other,[(0,0),(s.fault,1)])
    tr = s.trace(tx)
    steps = [k for k in tr['calls'] if k['to'] in (s.a['rewards'],s.a['royalties'])]
    need(tr.get('error') and len(steps)==2 and not steps[0].get('error') and
         number(steps[0]['output'])==sum(components(s,token)[0])>0 and
         steps[1].get('error') and any(c['to']==s.a['currency_63'] and c.get('error')
                                      for c in walk(steps[1])), 'Expected late royalty failure')
    changes = s.trace(tx,True)
    need(set(changes['pre'])==set(changes['post'])=={s.other} and
         set(changes['post'][s.other])=={'nonce'}, 'Partial transfer on failed batch')
    s.rejections.append(['ETH then broken royalty','Atomic rollback'])


def selected(s, token, holder, items):
    lp = s.snapshot()
    active = s.group_now()
    before = components(s,token)
    amount = []
    for asset,royalty in items:
        role = 'royalties' if royalty else 'rewards'
        value = s.one(role,'claimable(uint256,address)',token,asset)
        cash = s.cash(role,asset)
        need(cash==s.one(role,'liabilities(address)',asset)>=value>0,'Missing backed claim')
        amount.append((asset,role,value,cash,s.cash(holder,asset)))
    tx = batch(s,token,holder,items)
    answer,_ = s.step('selected claims',tx,claim=True)
    expected = [r[2] for r in amount]
    need(answer==[32,len(items),*expected], 'Wrong order or amount')
    for asset,role,value,cash,balance in amount:
        need(s.cash(holder,asset)==balance+value and
             s.one(role,'liabilities(address)',asset)==cash-value==s.cash(role,asset) and
             s.one(role,'claimable(uint256,address)',token,asset)==0, 'Unbacked claim')
    again,_ = s.step('empty repeat',tx,claim=True)
    need(again==[32,len(items),*([0]*len(items))] and active==s.group_now(), 'Repeated debit')
    now=s.snapshot()
    for i,coin in enumerate(s.legs):
        paid = before[i] if (coin,0) in items else [0,0]
        prior = lp[i]
        need(now[i] == (prior[0]-paid[0],prior[1]-paid[1],*prior[2:5],
                        prior[5]-sum(paid),prior[6]-sum(paid)), 'Wrong component or reserve debit')
    s.results['claims'].append(dict(ordinal=1+s.ids.index(token),units=list(map(str,expected)),
        books=[('royalty' if flag else 'lp')+'_'+('ETH' if not asset else 'ZZZ' if asset==s.legs[1]
               else 'mock63' if asset==s.fault else 'mock62') for asset,flag in items]))
    return expected


def interrupted(s):
    nft=s.ids[0]
    need(s.one('royalties','eligibleCount(address)',s.fault)==999 and
         s.one('royalties','eligibleCount(address)',s.healthy)==1000, 'Initial enrollment')
    trade_owner(s,nft,s.gov,s.other)
    s.reject('previous owner',batch(s,nft,s.gov,[(0,0)]),'Unauthorized')
    refused_batch(s,nft)
    before = components(s,nft)
    selected(s,nft,s.other,[(0,0),(s.healthy,1)])
    need(components(s,nft)==[[0,0],before[1]] and min(before[1])>0, 'Other LP asset consumed')
    trade_owner(s,nft,s.other,s.gov)
    need(s.full_rights()==s.last_rights,'Round-trip transfer or membership')
    s.fees(270,compound=True)
    contribute(s,999,True,35)
    need(s.one('royalties','eligibleCount(address)',s.fault)==999,
         'Growth enrolled blocked royalty currency')
    s.fund(SECOND)
    s.advance(365*DAY)
    s.toggle(False)
    s.checkpoint('restored')


def resume(s):
    s.begin()
    restore(s,args.prefix)
    interrupted(s)


if __name__ == '__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned = screen.restart(args,args.output)
    with owned as node:
        s=Aging(node,ctx,info,accounts,args.output)
        resume(s)
        s.finish()
