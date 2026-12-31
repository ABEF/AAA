"""Exercise RC1 Entry on both inputs across feed failures. Synthetic, isolated EVM only."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, labels, need, read, runner, sha

SEED = '97b86c679521ca88a28d020366a17902e060ff2c2a2204f3250bac6f5fc0ef03'
SUPPORT = '822e130e3d810f9403031bda52af52461ec4d2947aa994590219def35611334e'
ENTRY = 'd8a26d29ae29c2661c3e56e911f37c9d4e82b38ac7eabded39c9c6b80dbc086a'


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    baseline = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    entry = read(HERE/'rc_entry.sol.inc',ENTRY).decode('ascii')
    template = (HERE/'rc_prices.sol.inc').read_bytes()
    keys = dict(vault='vault',access='access',nft='nft',pools='pools',positions='position_manager',
                liquidity='liquidity',rewards='rewards',royalty='royalty_rewards',fees='fees',zzz='zzz',
                entry='activation_entry',policy='protocol_policy',oracle='oracle',stateView='state_view')
    constants = []
    for name,key in keys.items():
        interface = 'Extra' if name in ('entry','policy','oracle') else 'Read'
        constants.append(f'{interface} constant {name}={interface}(address(uint160(0x00{roles[key][2:]})));')
    # Only reuse typed interfaces and invariant checks from the paired fixtures.
    text = entry[:entry.index('    function attempt')] + template.decode('ascii')
    text = text.replace('ADDRESS_CONSTANTS','\n    '.join(constants))
    text = text.replace('INTERFACES',baseline[baseline.index('struct Key'):baseline.index('contract WalletCutover')])
    test = text.replace('    BOOKS',baseline[baseline.index('    function funds'):baseline.index('    function ledger')])
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'prices',seed,test))
    need(obs['native refusals']==obs['token refusals']=='36','Refusal count')
    for group,minimum in [('activation',100),('growth',5)]:
        for mode in ('ETH','ZZZ'):
            key = mode+' '+group
            need(int(obs[key+' credited USD18'])>=minimum*10**18 and int(obs[key+' added L'])>0
                 and 0<int(obs[key+' frame'])<32_000_000,key)
    receipt = a.output/'prices/private-run.txt'
    proof = dict(script=sha(Path(__file__).read_bytes()),template=sha(template),support=SUPPORT,roles=ROLES,
                 shared_inventory=ENTRY,harness=sha(test.encode('ascii')),
                 receipt=sha(receipt.read_bytes()),state=SEED,observed=obs,branches=2,
                 active_before=999,active_after_each=1000,physical_positions=2,frame_allowance=32_000_000,
                 scope='Synthetic USD feeds with controlled rounds and simulated read outages. '
                 'Two independent in-memory ETH and ZZZ activation then growth branches from the same seed. '
                 'Call frame deltas only. No cold admission, provider, live sources, actual source independence, '
                 'fees, public signing or pool qualification.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
