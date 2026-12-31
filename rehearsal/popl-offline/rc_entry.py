"""Only the private 999-active two-leg RC1 fixture. No deployment, network or signing."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, labels, need, read, runner, sha

SEED = '97b86c679521ca88a28d020366a17902e060ff2c2a2204f3250bac6f5fc0ef03'
SUPPORT = '822e130e3d810f9403031bda52af52461ec4d2947aa994590219def35611334e'


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    baseline = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    template = (HERE/'rc_entry.sol.inc').read_bytes()
    keys = dict(vault='vault', access='access', nft='nft', pools='pools', positions='position_manager',
                liquidity='liquidity', rewards='rewards', royalty='royalty_rewards', fees='fees', zzz='zzz',
                entry='activation_entry', policy='protocol_policy', oracle='oracle')
    constants = []
    for name,key in keys.items():
        interface = 'Extra' if name in ('entry','policy','oracle') else 'Read'
        constants.append(f'{interface} constant {name}={interface}(address(uint160(0x00{roles[key][2:]})));')
    target = template.decode('ascii').replace('ADDRESS_CONSTANTS','\n    '.join(constants))
    target = target.replace('INTERFACES',baseline[baseline.index('struct Key'):baseline.index('contract WalletCutover')])
    test = target.replace('    BOOKS',baseline[baseline.index('    function funds'):baseline.index('    function ledger')])
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'entry',seed,test))
    need(obs['rolled back calls']=='12' and 1<=int(obs['weight'])<=3,'Checks')
    for group,minimum in [('activation',100),('growth',5)]:
        need(int(obs[group+' credited USD18'])>=minimum*10**18 and int(obs[group+' added L'])>0 and
             0<int(obs[group+' frame'])<32_000_000,group)
    receipt = a.output/'entry/private-run.txt'
    proof = dict(script=sha(Path(__file__).read_bytes()), template=sha(template), support=SUPPORT, roles=ROLES,
                 harness=sha(test.encode('ascii')), receipt=sha(receipt.read_bytes()), state=SEED, observed=obs,
                 pause_only_retained_review=True, mint_pause_allowed_lp=True, restored_values_rejected_old_review=True,
                 exact_approvals=2, terminal_allowance=0, active_before=999, active_after=1000, physical_positions=2,
                 frame_allowance=32_000_000, scope='Pinned synthetic RC1 two-leg state, ZZZ input. Discarded sizing '
                 'and pause-only branches. Gas frame observations only, no cold estimates, fees, live quotes or RPC.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
