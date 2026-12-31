"""Check actual per-leg fees in the local RC1 snapshot, offline and unsigned."""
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
TRADE = 'b80efe4eca37f0873bebf0381b9f432dbfe0875f9bf87127f96f72c78aabe940'


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    baseline = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    prior = read(a.trader_fixture,TRADE).decode('ascii')
    trader, = re.findall(r'vm.prank\((address\(uint160\(0x00[0-9a-fA-F]{40}\)\))\);\s+actor.moveTo',prior)
    template = (HERE/'rc_fees.sol.inc').read_bytes()
    keys = dict(vault='vault', access='access', nft='nft', positions='position_manager',
                liquidity='liquidity', rewards='rewards', royalty='royalty_rewards', fees='fees', zzz='zzz',
                stateView='state_view', actor='external_actor')
    constants = [f'Read constant {k}=Read(address(uint160(0x00{roles[v][2:]})));' for k,v in keys.items()]
    target = template.decode('ascii').replace('ADDRESS_CONSTANTS','\n    '.join(constants)).replace('TRADER',trader)
    target = target.replace('INTERFACES',baseline[baseline.index('struct Key'):baseline.index('contract WalletCutover')])
    test = target.replace('    BOOKS',baseline[baseline.index('    function funds'):baseline.index('    function ledger')])
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'fees',seed,test))
    print(obs)
    for leg in ('main','residual'):
        need(int(obs[f'first {leg} ZZZ'])>0 and int(obs[f'resumed {leg} ETH'])>0,'Missing leg')
        for asset in ('ETH','ZZZ'):
            need(obs[f'repeat {leg} {asset}']=='0','Duplicate receipt')
    need(obs['refusals']=='3','Refusals')
    proof = dict(script=sha(Path(__file__).read_bytes()), template=sha(template), support=SUPPORT, roles=ROLES,
                 trader_fixture=TRADE, harness=sha(test.encode('ascii')), state=SEED, observed=obs,
                 receipt=sha((a.output/'fees/private-run.txt').read_bytes()), active=999, physical_positions=2,
                 scope='Synthetic local RC1. Per-leg V4 Q128 growth, both-asset split, transfer, paused ZZZ '
                 'claim, ETH after resume. Full liabilities across 1000 IDs twice. No cold estimate, '
                 'market, provider, wallet, keeper or production token qualification.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','trader-fixture','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
