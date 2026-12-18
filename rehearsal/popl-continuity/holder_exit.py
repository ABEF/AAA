"""Private call-only terminal path from day 1095. Never sends, signs or deploys."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/x) for x in ('v12-cohorts','v12-claims-delivery')]
from cohorts import Books, STAMP, number, trade_owner, crosses, batch, hash_rows, need, screen, record
from ledger import YEAR_THREE
from fanout import restart
from maximum import generated
from terminal import close, allocate, principal
from payments import COMPILER


def refusing_wallet(compiler, s, token):
    # External test receiver only. No ETH receiver. Its original operator can
    # transfer this single NFT to the other holder even while the payout fails.
    need(hashlib.sha256(compiler.read_bytes()).hexdigest()==COMPILER, 'Wrong fixture compiler')
    source = f"""// SPDX-License-Identifier: MIT
pragma solidity 0.8.37;
interface NFT {{ function transferFrom(address,address,uint256) external; }}
contract Rejecting {{
  function release() external {{
    require(msg.sender==address(uint160({number(s.gov)})));
    NFT(address(uint160({number(s.a['nft'])}))).transferFrom(address(this),address(uint160({number(s.other)})),{token});
  }}
}}"""
    body = dict(language='Solidity', sources={'Test.sol':dict(content=source)},settings=dict(
        evmVersion='cancun',outputSelection={'*':{'*':['evm.deployedBytecode.object']}}))
    raw = subprocess.run([str(compiler.resolve()),'--standard-json'], input=json.dumps(body).encode(),
                         capture_output=True, timeout=30, check=True)
    obj = json.loads(raw.stdout)
    need(not obj.get('errors'),'Receiver model compilation failed')
    return '0x'+obj['contracts']['Test.sol']['Rejecting']['evm']['deployedBytecode']['object']


def run(args):
    out=args.output.resolve()
    out.mkdir(exist_ok=False)
    snap=screen.load(args.state,YEAR_THREE)
    ctx,info,accounts,owned=screen.restart(args,out)
    with owned as node:
        s=Books(node,ctx,info,accounts,out)
        s.start()
        s.advance(snap['stamp']-STAMP,False)
        s.head=node.head()
        s.state,s.active,s.events_private=snap['overlay'],1000,[]
        s.main,s.residual=s.current=s.legs_now()
        need(s.full_rights()==snap['rights'] and s.current==tuple(snap['positions'][-1]['ids']),
             'Changed day-1095 ownership or positions')
        s.group=s.group_now()
        genesis=generated(s)
        # Reconstruct the changed share denominator and storage. The existing
        # prefix oracle reads its every share from the materialized Vault.
        with restart(s,genesis,'opening'):
            crosses(s)
            prior=[s.get('rewards','allocationTree(uint256)',k) for k in (s.bucket,0)]
            dust=[s.one('fees','dust(uint256,address)',s.bucket,k) for k in s.legs]
            total,amounts=close(s)
            fees=list(map(int,s.results['close']['final_fees']))
            need(min(fees)>0,'Both final fee currencies required')
            lots=[divmod(x+y,20) for x,y in zip(fees,dust,strict=True)]
            for k,old,expected in [(s.bucket,prior[0],[16*n+r for n,r in lots]),
                                   (0,prior[1],[2*n for n,r in lots])]:
                after=s.get('rewards','allocationTree(uint256)',k)
                need([x-y for x,y in zip(after,old,strict=True)]==[0,*expected],'Final fee split')
            rows=allocate(s,total,amounts,1000)
            need(all(min(v)>0 for v in rows.values()),'Both principal assets expected')
            print('Allocated all ordinals',flush=True)
            with restart(s,genesis,'allocated'):
                distribution(s,rows,amounts,args,genesis)
        record(out/'result.json',dict(prefix=YEAR_THREE,graph=screen.GRAPH_SHA, checks=s.results,
                 refused=s.rejections, projected_actions=len(s.costs),authority_signatures=False,
                 distribution_limit=24000000, public_transactions=0,deployment=False,sealing=False,
                 production_approved=False))
        print('Terminal path complete')


def distribution(s,rows,amounts,args,genesis):
    v,g=s.one,s.get
    paid=set()
    payments=[]
    remaining=amounts.copy()
    holder={i:s.gov for i in s.ids}
    holder[s.ids[-1]]=s.other
    def cash(who):
        return [s.cash(who,k) for k in s.legs]
    def backing():
        need(remaining==cash('migration')==[v('migration',f+'()') for f in ('remainingETH','remainingZZZ')],
             'Unpaid balances or counters differ')
    def send(ids):
        return s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,len(ids),*ids)
    def pay(ids,refuse=None):
        expected=[]
        before={holder[i]:cash(holder[i]) for i in ids}
        count,tr=s.step('push',send(ids),distribution=True)
        for i in ids:
            if i in paid or i==refuse:
                continue
            who=holder[i]
            expected.append([i,number(who),number(who),*rows[i]])
            paid.add(i)
            for k,n in enumerate(rows[i]):
                before[who][k]+=n
                remaining[k]-=n
            need(principal(s,i)==rows[i]+[257],'Wrong principal flags')
        emitted=s.events(tr,'migration','PrincipalPaid(uint256,address,address,uint256,uint256)')
        deferred=s.events(tr,'migration','PrincipalDeferred(uint256)')
        need(emitted==expected and count==[len(expected)] and deferred==([[refuse]] if refuse else []),
             'Unexpected payment, deferral or duplicate')
        need(all(cash(a)==b for a,b in before.items()),'Beneficiary balances')
        payments.extend(expected)
        backing()
    def move(i,who):
        trade_owner(s,i,holder[i],who)
        holder[i]=who
    def fallback(who,i):
        return s.tx(who,'migration','claimPrincipal(uint256,address)',i,number(who))
    def owed(i):
        return g('migration','claimablePrincipal(uint256)',i)
    a,b,c=s.ids[:3]
    move(a,s.other)
    s.reject('previous holder',fallback(s.gov,a),'Unauthorized')
    for n in range(0,320,32):
        pay(s.ids[n:n+32])
    move(b,s.other)
    # Lose the client-side progress list. Reconstruct from all allocation flags,
    # including one already-paid NFT that just changed owners.
    deltas=hash_rows(s.state)
    paid.clear()
    with restart(s,genesis,'interrupted'):
        for i in s.ids:
            amount=principal(s,i)
            need(amount[:2]==rows[i] and amount[2] in (1,257),'Reloaded an invalid principal')
            if amount[2]==257:
                paid.add(i)
        need(paid==set(s.ids[:320]) and owed(b)==[0,0] and v('migration','exitPhase()')==3,
             'Interrupted payout mismatch')
        backing()
        print('Recovered',len(paid),flush=True)
        pay([a,b,b,c])
        s.reject('paid NFT changed hands',fallback(s.other,b),'InvalidState')
        rejected=s.ids[320]
        wallet='0x'+'ef'*20
        need(wallet not in s.accounts and wallet not in s.state,'Wallet model collision')
        s.state[wallet]=dict(code=refusing_wallet(args.compiler,s,rejected))
        move(rejected,wallet)
        move(s.ids[321],s.other)
        pay(s.ids[320:352],rejected)
        need(owed(rejected)==rows[rejected] and cash(wallet)==[0,0],'Partial rejected payment')
        s.reject('prior owner after failure',fallback(s.gov,rejected),'Unauthorized')
        # No impersonation of the receiver. Its local runtime makes the NFT call.
        tx=dict(to=wallet,data='0x'+screen.selector('release()').removeprefix('0x'),gas=hex(24000000),
                **{'from':s.gov})
        s.step('receiver releases NFT',tx)
        holder[rejected]=s.other
        need(v('nft','ownerOf(uint256)',rejected)==number(s.other),'Ownership after rejection')
        pay([rejected,b,rejected])
        for n in range(352,1000,32):
            pay(s.ids[n:n+32])
        need(len(paid)==len(payments)==1000 and remaining==[0,0],'Incomplete distribution')
        s.step('allow ordinary rewards',s.tx(s.gov,'access','setPaused(bool)',0))
        s.reject('closed LP',s.tx(s.gov,'migration','resume(uint256,bytes32,uint128,uint256)',
                                  s.bucket,s.pool,1,s.until),'LPExitLocked')
        s.reject('new harvest',s.tx(s.gov,'vault','collectFees(uint256,uint256)',s.bucket,s.until),'LPExitLocked')
        s.results['payouts']=dict(interrupted_at=320, restart_state_sha256=deltas,reloaded=1000,
            rejected=1, retry_paid_current_owner=True,paid=len(paid),beneficiaries=len(set(holder.values())),
            ordered_payments_sha256=hash_rows(payments),remaining=remaining,
            calls=sum(x['action']=='push' for x in s.costs),
            largest_push_trace_gas=max(x['trace_gas'] for x in s.costs if x['action']=='push'))
        after_exit(s,rejected,move)
        backing()


def after_exit(s,i,move):
    v=s.one
    asset=number(s.a['currency_63'])
    amount=lambda:v('royalties','claimable(uint256,address)',i,asset)
    old=amount()
    weight=v('royalties','weightOf(uint256)',i)
    need(weight in (1,2,3) and v('royalties','eligibleWeight(address)',asset)==1500,'Cohort')
    s.step('new royalties',s.tx(s.gov,'currency_63','mint(address,uint256)',number(s.a['royalties']),4500))
    s.step('sync after exit',s.tx(s.gov,'royalties','sync(address)',asset))
    need(amount()-old==weight*3,'Post-exit weighting')
    move(i,s.gov)
    s.reject('former owner reward',batch(s,i,s.other,[(asset,1)]),'Unauthorized')
    items=[(k,0) for k in s.legs]+[(asset,1)]
    due=[v('rewards','claimable(uint256,address)',i,k) for k in s.legs]+[amount()]
    need(min(due)>0,'Expected surviving claims')
    before=[s.cash(s.gov,k) for k,_ in items]
    tx=batch(s,i,s.gov,items)
    for expected in [due,[0]*3]:
        got,_=s.step('exit rewards',tx,claim=True)
        need(got==[32,3,*expected],'Wrong claim after exit')
    for (k,r),start,n in zip(items,before,due,strict=True):
        role='royalties' if r else 'rewards'
        need(s.cash(s.gov,k)==start+n and v(role,'liabilities(address)',k)==s.cash(role,k)
             and not v(role,'claimable(uint256,address)',i,k),'Unfunded or missing claim')
    s.results['surviving_rewards']=dict(weight=weight,prior_currency_units=old,new_units=3*weight,
                                      lp_and_royalty_claim=list(map(str,due)),repeated=[0]*3)


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--state',required=True,type=Path)
    cli.add_argument('--compiler',required=True,type=Path)
    run(cli.parse_args())
