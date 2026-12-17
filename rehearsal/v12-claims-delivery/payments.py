"""Isolated simulation only. The V12 graph stays pinned, two external token models vary."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'v12-aging'))
from settle import Aging, DAY, screen, need, RECEIPT, batch, number, trade_owner
from measure import digest, selector
from series import record

COMPILER = '967743b2d12155f59a0ddf9410afe25c7deaa73f4fe3d33c4dc0739f627d9ec9'
CLAIMABLE = 'claimable(uint256,address)'
ZERO = '0x'+'0'*64


def variants(compiler):
    need(hashlib.sha256(compiler.read_bytes()).hexdigest() == COMPILER, 'Fixture compiler')
    source = HERE/'PaymentFixtures.sol'
    data = dict(language='Solidity', sources={source.name:dict(content=source.read_text('utf-8'))},
                settings=dict(evmVersion='cancun', outputSelection={'*':{'*':['evm.deployedBytecode.object']}}))
    run = subprocess.run([str(compiler.resolve()), '--standard-json'], input=json.dumps(data).encode(),
                         capture_output=True, timeout=30, check=True)
    obj = json.loads(run.stdout)
    need(not obj.get('errors'), 'Fixture compilation')
    return {name:'0x'+row['evm']['deployedBytecode']['object']
            for name,row in obj['contracts'][source.name].items() if name in ('FlagTransfer','LegacyTransfer')}


def token(s, index, runtime):
    role = 'currency_'+str(index)
    addr = s.a[role]
    coin = number(addr)
    ledger = s.a['royalties']
    need(s.cash(ledger,coin)==RECEIPT==s.one('royalties','openingPool(address)',coin),'Fixture backing')
    slot = digest(number(ledger).to_bytes(32,'big') + (2).to_bytes(32,'big'))
    # Only the external currency in this call overlay changes. Retain the actual opening balance.
    s.state[addr] = dict(code=runtime, stateDiff={ZERO:ZERO, '0x'+format(1,'064x'):ZERO,
                                              slot:'0x'+format(RECEIPT,'064x')})
    need(s.cash(ledger,coin)==RECEIPT and s.cash(s.gov,coin)==s.cash(s.other,coin)==0,'Model balance')
    s.step('Sync '+role,s.tx(s.gov,'royalties','sync(address)',coin))
    need(s.one('royalties','liabilities(address)',coin)==RECEIPT,'Unfunded')
    return coin


def verify(s, codes):
    s.begin()
    s.advance(2*DAY,False)
    flagged,legacy=(token(s,i,codes[k]) for i,k in ((63,'FlagTransfer'),(62,'LegacyTransfer')))
    nft=s.ids[0]
    owner=s.gov
    ledger=s.a['royalties']
    def set_mode(mode,who):
        s.step('Set model permission '+str(mode),s.tx(s.gov,'currency_63','fixtureMode(uint256,address)',mode,number(who)))
    def owed(coin):
        return s.one('royalties',CLAIMABLE,nft,coin)
    def failed(label,tx,signature,first):
        trace=s.trace(tx)
        need(trace.get('error') and trace.get('output','')[:10]==selector(signature),
             label+' unexpected refusal '+trace.get('output','')[:10])
        outcomes=[row for row in trace['calls'] if row['to']==ledger]
        need(len(outcomes)==1+int(first) and outcomes[-1].get('error') and
             (not first or (not outcomes[0].get('error') and number(outcomes[0]['output'])==due)),
             'Unexpected subclaim order')
        delta=s.trace(tx,True)
        need(set(delta['pre'])==set(delta['post'])=={tx['from']} and
             set(delta['post'][tx['from']])=={'nonce'},'Persistent debit on revert')
        s.rejections.append([label,signature])
    due=owed(legacy)
    need(due==owed(flagged)>0,'Expected both currencies')
    both=batch(s,nft,owner,[(legacy,1),(flagged,1)])
    for mode,who,reason in [(1,owner,'Frozen()'),(2,owner,'Restricted()'),(3,ledger,'Restricted()'),
                            (4,owner,'SafeERC20FailedOperation(address)'),
                            (5,owner,'UnsupportedToken(address)'),(6,owner,'UnsupportedToken(address)')]:
        set_mode(mode,who)
        need(owed(flagged)==due==owed(legacy),'Good read before refused transfer')
        failed('Mixed claim mode '+str(mode),both,reason,True)
    set_mode(2,owner)
    def pay(coin,holder):
        tx=batch(s,nft,holder,[(coin,1)])
        for expected in [due,0]:
            result,_=s.step('Selected claim' if expected else 'Repeat',tx,claim=True)
            need(result==[32,1,expected] and s.cash(holder,coin)==due and not owed(coin) and
                 s.cash(ledger,coin)==s.one('royalties','liabilities(address)',coin)==
                 s.one('royalties','accounted(address)',coin)==RECEIPT-due,'Claim backing or repeat')
    pay(legacy,owner)
    need(owed(flagged)==due and s.cash(ledger,flagged)==RECEIPT,'Healthy claim leaked')
    set_mode(1,owner)
    trade_owner(s,nft,owner,s.other)
    s.reject('previous holder',batch(s,nft,owner,[(flagged,1)]),'Unauthorized')
    failed('Freeze after transfer',batch(s,nft,s.other,[(flagged,1)]),'Frozen()',False)
    s.advance(33*DAY,False)
    set_mode(0,owner)
    need(owed(flagged)==due,'Outstanding amount')
    pay(flagged,s.other)
    need(s.cash(owner,flagged)==s.cash(s.other,legacy)==0 and
         s.node.head()['stateRoot']==s.head['stateRoot'] and not s.node.reconstruct,'Owner or chain drift')
    return dict(graph_sha256=screen.GRAPH_SHA, models={k:digest(bytes.fromhex(v[2:])) for k,v in codes.items()},
                fixture_compiler_sha256=COMPILER, initial_per_token=RECEIPT, per_holder_paid_per_token=due,
                after_recovery_per_token=RECEIPT-due, failures=s.rejections, unchanged_after_revert=True,
                simulated_claims=[row for row in s.costs if row['cap']==12_000_000], submitted=0, approved=False,
                scope='Two external test token runtimes over the populated local V12 graph. No token admission or live proof.')


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--compiler',required=True,type=Path)
    args=cli.parse_args()
    codes=variants(args.compiler)
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,lab=screen.restart(args,args.output)
    with lab as node:
        result=verify(Aging(node,ctx,info,accounts,args.output),codes)
    record(args.output/'result.json',result)
    print('Payment recovery matched',len(result['failures']),'refusals')
