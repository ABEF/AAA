"""Two-provider eth_call benchmark of real alternate pools only. No transactions."""
import argparse
import re
from survey import (Public, POOL, OBSERVER, QUOTER, ROOT, END, BLOCK, ZERO, ZZZ, call,
                    digest, keccak256, load, need, parse, save, word)
from book_events import candidates
from demand import matched, project, BUDGETS, UNIT

SIG='quoteExactInputSingle(((address,address,uint24,int24,address),bool,uint128,bytes))'


def plan(inventory):
    pools=inventory['pools']
    by_id={p['id']:p for p in pools}
    observer=by_id[OBSERVER]
    # The observer supplies common inventory units only. No call to its hook.
    s=observer['sqrt_x96']
    scenarios=matched(s,observer['tick'])
    eligible=candidates(pools)
    orders=[]
    for i in eligible:
        p=by_id[i]
        if not p['liquidity']:
            continue
        def add(kind,size,direction,gross):
            need(0<gross<1<<127 and type(direction) is bool,'Invalid input')
            orders.append(dict(id=i,scenario=kind,budget_eth=size,zero_for_one=direction,amount_in=gross))
        for c in scenarios:
            result=project(c,p['fee'],p['protocol_fee'])
            need(result['reason'] is None and result['swap'],'Deep sizing failed')
            swap=result['swap']
            add(c['scenario'],c['budget_eth'],swap['zero_for_one'],swap['amount_in'])
        for down in (True,False):
            # Literal full-size controls are not typical rebalance sizes.
            for size in BUDGETS:
                add('whole',size,down,size*UNIT if down else (size*UNIT*s*s)>>192)
            add('small',0,down,10**12 if down else (10**12*p['sqrt_x96']**2)>>192)
    return orders


def classify(key,response):
    if type(response) is dict:
        reason='opaque_refusal'
        selector=lambda s:keccak256(s.encode())[:4]
        inner=selector('NotEnoughLiquidity(bytes32)')+word(key)
        expected=selector('UnexpectedRevertBytes(bytes)')+word(32)+word(len(inner))+inner+bytes(28)
        if response.get('revert')=='0x'+expected.hex():
            reason='incomplete_input'
        return dict(status=reason,code=response['error'])
    out,used=parse(response,2)
    need(out<1<<127 and 0<used<500000,'Malformed quote')
    return dict(status='quoted' if out else 'zero',amount_out=out,inner_gas=used)


def request_plan(inventory):
    need(inventory['hash']==BLOCK and inventory['block']==END,'Wrong block')
    pools={p['id']:p for p in inventory['pools']}
    orders=plan(inventory)
    calls=[]
    for t in orders:
        p=pools[t['id']]
        need(p['id']!=POOL and p['hook']==ZERO and p['fee']<20000,'Not an alternate')
        calls.append(call(QUOTER,SIG,32,ZERO,ZZZ,p['fee'],p['spacing'],ZERO,int(t['zero_for_one']),
                          t['amount_in'],256,0))
    return orders,calls


def read_quotes(q,inventory):
    from capture import HOSTS
    q.verify(True)
    orders,calls=request_plan(inventory)
    values=[q.many(h,calls,quote=True) for h in HOSTS]
    for order,a,b in zip(orders,*values,strict=True):
        replies=[classify(order['id'],v) for v in (a,b)]
        order['replies']=replies
        order['agreed']=replies[0]==replies[1]
    q.verify()
    return dict(anchor=BLOCK,inventory=digest(inventory),calls=digest(calls),posts=q.posts,orders=orders)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('state')
    cli.add_argument('output')
    args=cli.parse_args()
    for path in (args.output,args.state):
        need(re.fullmatch('cache-serial-v12-venues-[0-9]{1,3}',path),'Fresh project cache only')
    out=ROOT/args.output
    out.mkdir(exist_ok=False)
    doc=read_quotes(Public(),load(ROOT/args.state/'POOLS.json'))
    save(out/'QUOTES.json',doc)
    print(len(doc['orders']),'inputs,',sum(x['agreed'] for x in doc['orders']),'identical responses')
