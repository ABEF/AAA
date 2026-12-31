"""Offline RC1 LP conversion recovery. Existing synthetic state and real contracts only."""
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
FEES = 'c4002420a7ad022a882882a7b5e9ba20cc37b203990d7642ca79b8d5ea866f2f'


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    baseline = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    fees = read(HERE/'rc_fees.sol.inc',FEES).decode('ascii')
    prior = read(a.fixture/'test/Maximum.t.sol',TRADE).decode('ascii')
    trader, = re.findall(r'vm.prank\((address\(uint160\(0x00[0-9a-fA-F]{40}\)\))\);\s+actor.moveTo',prior)
    template = (HERE/'rc_convert.sol.inc').read_bytes()
    keys = dict(vault='vault',access='access',nft='nft',positions='position_manager',
                liquidity='liquidity',rewards='rewards',royalty='royalty_rewards',fees='fees',zzz='zzz',
                stateView='state_view',actor='external_actor',manager='pool_manager',converter='lp_converter',
                executor='lp_v4_executor',oracle='oracle',pools='pools')
    constants = [f'Read constant {k}=Read(address(uint160(0x00{roles[v][2:]})));' for k,v in keys.items()]
    # Reuse the pinned interfaces and independent fee/balance checks, never the older test body.
    support = fees[fees.index('interface Checks'):fees.index('    function testMaximum')]
    target = fees[:fees.index('// Run on')] + 'INTERFACES\n' + template.decode('ascii').replace('FEE_SUPPORT',support)
    target = target.replace('ADDRESS_CONSTANTS','\n    '.join(constants)).replace('TRADER',trader)
    target = target.replace('INTERFACES',baseline[baseline.index('struct Key'):baseline.index('contract WalletCutover')])
    test = target.replace('    BOOKS',baseline[baseline.index('    function funds'):baseline.index('    function ledger')])
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'convert',seed,test))
    print(obs)
    need(obs['refusals']=='5' and int(obs['stale minimum wei'])>int(obs['output wei'])>=int(obs['minimum wei'])>0,
         'Expected slippage and revised quote')
    need(min(int(obs[k])for k in ('converted claim wei','input ZZZ','source paid'))>0,'Both payout paths')
    proof = dict(script=sha(Path(__file__).read_bytes()), template=sha(template), support=SUPPORT, roles=ROLES,
                 trader_fixture=TRADE,fee_support=FEES,harness=sha(test.encode('ascii')),state=SEED,observed=obs,
                 receipt=sha((a.output/'convert/private-run.txt').read_bytes()),active=999,physical_positions=2,
                 scope='Synthetic local RC1. Two-leg state, four IDs reduced to three, personal and collective '
                 'LP credits. Two royalties sampled unchanged. No cold estimate, production route, actual '
                 'provider, signer, wallet, fees or keeper scheduling.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
