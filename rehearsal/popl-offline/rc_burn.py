"""RC1 reserve interruption, same-pool buyback and exact burn review in an isolated EVM."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rc_handoff import ROLES, labels, need, read, runner, sha

SEED = '97b86c679521ca88a28d020366a17902e060ff2c2a2204f3250bac6f5fc0ef03'
SUPPORT = '822e130e3d810f9403031bda52af52461ec4d2947aa994590219def35611334e'
FEES = 'c4002420a7ad022a882882a7b5e9ba20cc37b203990d7642ca79b8d5ea866f2f'
TRADE = 'b80efe4eca37f0873bebf0381b9f432dbfe0875f9bf87127f96f72c78aabe940'


def piece(body, start, end):
    return body[body.index(start):body.index(end)]


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json', SEED)
    roles = json.loads(read(a.roles, ROLES))[0]
    wallet = read(HERE/'rc_wallet_move.sol.inc', SUPPORT).decode('ascii')
    fees = read(HERE/'rc_fees.sol.inc', FEES).decode('ascii')
    prior = read(a.fixture/'test/Maximum.t.sol', TRADE).decode('ascii')
    trader, = re.findall(r'vm.prank\((address\(uint160\(0x00[0-9a-fA-F]{40}\)\))\);\s+actor.moveTo', prior)
    template = (HERE/'rc_burn.sol.inc').read_bytes()
    keys = dict(vault='vault', access='access', nft='nft', positions='position_manager',
                liquidity='liquidity', rewards='rewards', royalty='royalty_rewards', fees='fees', zzz='zzz',
                stateView='state_view', actor='external_actor', manager='pool_manager', pools='pools',
                purchase='buyback', oracle='oracle')
    constants = [f'Read constant {k}=Read(address(uint160(0x00{roles[v][2:]})));' for k,v in keys.items()]
    target = template.decode('ascii').replace('ADDRESS_CONSTANTS','\n    '.join(constants)).replace('TRADER',trader)
    interfaces = piece(wallet,'struct Key','contract WalletCutover') + piece(fees,'interface Checks','contract FeeReview')
    helpers = (piece(wallet,'    function funds','    function ledger') +
               piece(fees,'    function balance','    function reject') +
               piece(fees,'    function collect(string','    function owed'))
    test = target.replace('INTERFACES',interfaces).replace('    HELPERS',helpers)
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a, 'burn', seed, test))
    need(obs['refusals'] == '12' and obs['policy refusals'] == '4', 'Buyback refusals')
    need(int(obs['temporary maximum USD18']) == int(obs['spent USD18']) < int(obs['original maximum USD18']),
         'Temporary policy and consumed ceiling')
    need(int(obs['supply delta']) == int(obs['direct ZZZ']) + int(obs['purchased ZZZ']), 'Supply')
    need(all(int(obs[k])>0 for k in ('direct ZZZ','purchased ZZZ','input wei','next ETH','spent USD18',
                                    'out main ZZZ','out residual ZZZ','back main ETH','back residual ETH')),
         'Both legs, both reserves and later collection')
    proof = dict(script=sha(Path(__file__).read_bytes()), template=sha(template), support=SUPPORT, roles=ROLES,
                 trader_fixture=TRADE, fee=FEES, harness=sha(test.encode('ascii')), state=SEED, observed=obs,
                 receipt=sha((a.output/'burn/private-run.txt').read_bytes()), active=999, physical_positions=2,
                 scope='Synthetic local RC1 fees and burnable ZZZ, controlled keeper and venue stops, exact supply change '
                 'and per-ID LP comparisons. No live token, issuer, provider, scheduler or gas qualification.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)
    print(obs)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name, type=Path, required=True)
    run(cli.parse_args())
