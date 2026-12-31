"""Reprice RC1's incumbent and final inventory from v4 ticks and liquidity independently."""
import argparse
from decimal import Decimal, ROUND_CEILING, localcontext
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, labels, need, read, runner, sha
from rc_native import ENTRY, SEED, SUPPORT, WALLET

Q96 = 1 << 96
UNIT = 10**18


def sqrt_x96(encoded):
    tick = encoded - 887272
    need(-887272<=tick<=887272,'tick domain')
    with localcontext() as ctx:
        ctx.prec = 130
        price = Decimal('1.0001') ** tick
        return int((price.sqrt()*Q96).to_integral_value(rounding=ROUND_CEILING))


def principal(mark, spot):
    amounts = [0,0]
    for leg in ('main','residual'):
        a,b = (sqrt_x96(mark[leg+' '+k]) for k in ('lower','upper'))
        size = mark[leg+' L']
        need(0<a<b and size>0,'geometry')
        x = min(b,max(a,spot))
        amounts[0] += (size*Q96*(b-x))//(b*x)
        amounts[1] += (size*(x-a))//Q96
    return amounts


def section(obs, prefix):
    return {k[len(prefix)+1:]:v for k,v in obs.items() if k.startswith(prefix+' ')}


def model(obs, action):
    prices = obs['eth'], obs['zzz']
    def usd(amounts):
        return sum(n*p//UNIT for n,p in zip(amounts,prices,strict=True))
    data = section(obs,'plain '+action)
    before, after = section(data,'before'),section(data,'after')
    def pair(values,key):
        return [values[key+'0'],values[key+'1']]
    for mark in before,after:
        need(principal(mark,mark['spot'])==pair(mark,'amount'),'raw principal')
    need(before['spot']!=after['spot']==data['mark'],'repricing')
    for key in ('main lower','main upper','residual lower','residual upper','residual L'):
        need(before[key]==after[key],key)
    need(after['main L']>before['main L'],'main grew')
    # Prior dust is settled to incumbents before these two separate receipts.
    old_buffer = [before['idle'+k]+before['reserve'+k]+data['prior'+k]//20 for k in ('0','1')]
    fresh = [x//20 for x in pair(data,'balancing')]
    need(all(after['idle'+str(i)]>=old_buffer[i]+fresh[i] for i in range(2)),'incumbent spend')
    need(pair(after,'reserve')==[0,0],'compound pulled')
    repriced = usd(principal(before,after['spot']))
    old_nav = repriced+usd(old_buffer)+usd(fresh)
    new_lp = usd(principal(after,after['spot']))
    new_nav = new_lp+usd(pair(after,'idle'))
    net = new_nav-old_nav
    issued, remainder = divmod(before['supply']*net,old_nav)
    need(issued>0 and issued==data['minted']==after['shares']-before['shares']==
         after['supply']-before['supply'],'issuance')
    need(0<=new_nav*before['supply']-old_nav*after['supply']==remainder<old_nav,'non-dilution')
    need(net==data['net']==data['verified'] and new_lp-repriced==data['deployed'],'independent valuation')
    raw = data['input']*prices[int(action=='grow')]
    need(raw//UNIT==data['credit']==data['gross'] and (raw+UNIT-1)//UNIT==data['upper'],'input')
    need(min(net,new_lp-repriced)*100>=97*data['upper'],'marginal floor')
    stale_nav = old_nav-repriced+usd(pair(before,'amount'))
    need(stale_nav!=old_nav and (new_nav-stale_nav)*before['supply']//stale_nav!=issued,'stale control')
    return dict(incumbent_nav=old_nav,final_nav=new_nav,net_added=net,shares=issued,
                deployed=new_lp-repriced,incumbent_rounding_numerator=remainder,
                pre_swap_principal=usd(pair(before,'amount')),repriced_principal=repriced)


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    baseline = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    entry = read(HERE/'rc_entry.sol.inc',ENTRY).decode('ascii')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(a.fixture/'test/Maximum.t.sol',WALLET).decode('ascii'))
    template = (HERE/'rc_share_nav.sol.inc').read_bytes()
    keys = dict(vault='vault',access='access',nft='nft',pools='pools',positions='position_manager',
                liquidity='liquidity',royalty='royalty_rewards',fees='fees',zzz='zzz',pricing='contribution_pricing',
                entry='activation_entry',policy='protocol_policy',oracle='oracle',actor='external_actor',
                stateView='state_view')
    constants = []
    for name,key in keys.items():
        interface = 'Extra' if name in ('entry','policy','oracle') else 'Read'
        constants.append(f'{interface} constant {name}={interface}(address(uint160(0x00{roles[key][2:]})));')
    text = entry[:entry.index('    function owed')] + template.decode('ascii')
    text = text.replace('ADDRESS_CONSTANTS','\n    '.join(constants)).replace('TRADER',trader)
    test = text.replace('INTERFACES',baseline[baseline.index('struct Key'):baseline.index('contract WalletCutover')]).replace('    BOOKS','')
    a.output.mkdir(exist_ok=False)
    obs = {k:int(v) for k,v in labels(runner(a,'shares',seed,test)).items()}
    need(section(obs,'extra')==section(obs,'plain'),'forced surplus')
    result = {key:model(obs,key) for key in ('activate','grow')}
    receipt = a.output/'shares/private-run.txt'
    proof = dict(script=sha(Path(__file__).read_bytes()),template=sha(template),support=SUPPORT,roles=ROLES,
                 shared_inventory=ENTRY,actor_fixture=WALLET,harness=sha(test.encode('ascii')),
                 receipt=sha(receipt.read_bytes()),state=SEED,observed=obs,independent=result,
                 transferred_before_growth=True,active_before=999,active_after=1000,physical_positions=2,
                 frame_allowance=32_000_000,donation_eth_wei=UNIT,donation_zzz_raw=100*UNIT,
                 scope='Synthetic local prices. ETH activation, transfer then ZZZ growth with and without '
                 'forced ETH via fixture balance change and transferred ZZZ. Independent mathematical tick '
                 'checks only at the tested ticks. No live execution, provider gas, or market qualification.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)
    print(result)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
