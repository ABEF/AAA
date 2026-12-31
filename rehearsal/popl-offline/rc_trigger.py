"""Ordinary RC1 confirmation and price adjustment, using isolated in-memory EVM state."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_adjust import ENTRY, FEES, SEED, SUPPORT, TRADE, piece
from rc_handoff import ROLES, labels, need, read, runner, sha

ADJUST = '88280c4b2e795f652830c55ac65dd5bb42fe179d84fb34feea1c61733c8d080c'


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    wallet = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    entry = read(HERE/'rc_entry.sol.inc',ENTRY).decode('ascii')
    fee = read(HERE/'rc_fees.sol.inc',FEES).decode('ascii')
    adjust = read(HERE/'rc_adjust.sol.inc',ADJUST).decode('ascii')
    prior = read(a.fixture/'test/Maximum.t.sol',TRADE).decode('ascii')
    trader, = re.findall(r'vm.prank\((address\(uint160\(0x00[0-9a-fA-F]{40}\)\))\);\s+actor.moveTo',prior)
    template = (HERE/'rc_trigger.sol.inc').read_bytes()
    keys = dict(vault='vault',access='access',nft='nft',positions='position_manager',
                liquidity='liquidity',rewards='rewards',royalty='royalty_rewards',fees='fees',zzz='zzz',
                stateView='state_view',actor='external_actor',pools='pools',policy='portfolio_policy',
                strategy='strategy',confirmation='rebalance_confirmation',
                ethA='eth_feed_a',ethB='eth_feed_b',zzzA='zzz_feed_a',zzzB='zzz_feed_b')
    constants = [f'Read constant {k}=Read(address(uint160(0x00{roles[v][2:]})));' for k,v in keys.items()]
    declarations = piece(adjust,'Vm constant vm','    HELPERS').rstrip().replace('ADDRESS_CONSTANTS','\n    '.join(constants))
    interfaces = (piece(wallet,'struct Key','contract WalletCutover') + piece(fee,'interface Checks','contract FeeReview') +
                  piece(adjust,'interface Policy','contract AdjustmentReview'))
    helpers = (piece(wallet,'    function funds','    function ledger') +
               piece(entry,'    function holderSet','    function rawAmount').replace('if(item!=id)','') +
               piece(fee,'    function balance','    function principal') +
               piece(fee,'    function owed','    function payout') +
               piece(fee,'    function reconcile','    function testMaximum') +
               piece(adjust,'    function mark','    function mode') +
               piece(adjust,'    function set(Read','    function testMaximum'))
    target = template.decode('ascii').replace('DECLARATIONS',declarations).replace('TRADER',trader)
    test = target.replace('INTERFACES',interfaces).replace('    HELPERS',helpers).replace(
        '        FIXTURE',piece(adjust,'        vm.chainId','        mode(false)')).replace('DIRECTION',str(a.side))
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'trigger',seed,test))
    print(obs)
    need(obs['refusals']=='5' and obs['side']==str(a.side) and obs['interval']=='43200' and
         all(int(obs[k])>0 for k in ('new pair main L','residual L')),'transition')
    proof = dict(script=sha(Path(__file__).read_bytes()), template=sha(template), support=SUPPORT, roles=ROLES,
                 trader_fixture=TRADE, entry=ENTRY, fee=FEES, adjust=ADJUST,
                 harness=sha(test.encode('ascii')), state=SEED, observed=obs,
                 receipt=sha((a.output/'trigger/private-run.txt').read_bytes()),active=999,
                 scope='Synthetic local RC1 ordinary trigger while main remains active, 8499/8501 bps of actual boundary distance. Simulated feed and trader, 113s interrupted wait and 300s recovery wait. No real scheduler, market corroboration, cold gas or provider proof.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--side',type=int,choices=(1,2),required=True)
    run(cli.parse_args())
