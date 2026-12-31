"""RC1 native ETH, moving price and holder change. No transactions, services or keys."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, labels, need, read, runner, sha

SEED = '97b86c679521ca88a28d020366a17902e060ff2c2a2204f3250bac6f5fc0ef03'
SUPPORT = '822e130e3d810f9403031bda52af52461ec4d2947aa994590219def35611334e'
ENTRY = 'd8a26d29ae29c2661c3e56e911f37c9d4e82b38ac7eabded39c9c6b80dbc086a'
WALLET = 'b80efe4eca37f0873bebf0381b9f432dbfe0875f9bf87127f96f72c78aabe940'


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    baseline = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    entry = read(HERE/'rc_entry.sol.inc',ENTRY).decode('ascii')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(a.fixture/'test/Maximum.t.sol',WALLET).decode('ascii'))
    template = (HERE/'rc_native.sol.inc').read_bytes()
    keys = dict(vault='vault',access='access',nft='nft',pools='pools',positions='position_manager',
                liquidity='liquidity',rewards='rewards',royalty='royalty_rewards',fees='fees',zzz='zzz',
                entry='activation_entry',policy='protocol_policy',oracle='oracle',actor='external_actor',
                stateView='state_view')
    constants = []
    for name,key in keys.items():
        interface = 'Extra' if name in ('entry','policy','oracle') else 'Read'
        constants.append(f'{interface} constant {name}={interface}(address(uint160(0x00{roles[key][2:]})));')
    # Reuse the exact inventory, ledger invariants and interfaces. No previous test path is executed.
    text = entry[:entry.index('    function rawAmount')]
    text += entry[entry.index('    function owed'):entry.index('    function attempt')]
    text += template.decode('ascii')
    text = text.replace('ADDRESS_CONSTANTS','\n    '.join(constants)).replace('TRADER',trader)
    text = text.replace('INTERFACES',baseline[baseline.index('struct Key'):baseline.index('contract WalletCutover')])
    test = text.replace('    BOOKS',baseline[baseline.index('    function funds'):baseline.index('    function ledger')])
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'native',seed,test))
    need(obs['refusals']=='13' and 1<=int(obs['weight'])<=3,'Checks')
    for group,minimum in [('activation',100),('growth',5)]:
        need(int(obs[group+' credited USD18'])>=minimum*10**18 and int(obs[group+' added L'])>0 and
             obs[group+' added L']!=obs[group+' prior L'] and 0<int(obs[group+' frame'])<32_000_000,group)
    receipt = a.output/'native/private-run.txt'
    proof = dict(script=sha(Path(__file__).read_bytes()),template=sha(template),support=SUPPORT,roles=ROLES,
                 shared_inventory=ENTRY,actor_fixture=WALLET,harness=sha(test.encode('ascii')),
                 receipt=sha(receipt.read_bytes()),state=SEED,observed=obs,transferred_before_growth=True,
                 active_before=999,active_after=1000,physical_positions=2,frame_allowance=32_000_000,
                 scope='Synthetic local ETH fixture. Sizing and retry branches discarded. Frame deltas only, '
                 'no provider estimates, cold budget admission, fees, signatures or live pool.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
