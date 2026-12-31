"""Run one private RC1 authority cutover in an isolated EVM. No live chain or signer."""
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
    template = (HERE/'rc_turnover.sol.inc').read_bytes()
    keys = dict(vault='vault', access='access', nft='nft', positions='position_manager',
                liquidity='liquidity', rewards='rewards', royalty='royalty_rewards', fees='fees', zzz='zzz',
                confirm='rebalance_confirmation', policy='protocol_policy')
    constants = []
    for name,key in keys.items():
        interface = 'Role' if name in ('confirm','policy') else 'Read'
        constants.append(f'{interface} constant {name}={interface}(address(uint160(0x00{roles[key][2:]})));')
    target = template.decode('ascii').replace('ADDRESS_CONSTANTS','\n    '.join(constants))
    target = target.replace('INTERFACES',baseline[baseline.index('struct Key'):baseline.index('contract WalletCutover')])
    target = target.replace('    BOOKS',baseline[baseline.index('    function funds'):baseline.index('    function ledger')])
    holders = entry[entry.index('    function holderSet'):entry.index('    function rawAmount')]
    need(holders.count('if(item!=id)')==1,'Holder loop changed')
    test = target.replace('    HOLDERS',holders.replace('if(item!=id)',''))
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'turnover',seed,test))
    need(obs['denials']=='15' and int(obs['initial revision'])+4==int(obs['terminal revision']), 'Cutover')
    receipt = a.output/'turnover/private-run.txt'
    proof = dict(script=sha(Path(__file__).read_bytes()), template=sha(template), support=SUPPORT, entry=ENTRY,
                 roles=ROLES,harness=sha(test.encode('ascii')), receipt=sha(receipt.read_bytes()), state=SEED,
                 observed=obs, nfts=1000,active=999,physical_positions=2,
                 repeated_notice_hash_changed=True, stale_notice_cancellation_rejected=True,
                 independent_guardian_and_both_nominations_survived_keeper_revocation=True,
                 same_nominee_old_accept_payloads_executable=['governance','mint_recipient'],
                 delayed_clear_can_remove_other_nominee=['governance','mint_recipient'],
                 final_mint_recipient_unchanged=True, paused_replacement_keeper_reset=True,
                 scope='Synthetic local callers, pinned RC1 two-leg state, two discarded branches. Calls only. '
                       'No actual signature, nonce, transport, funded payment, chain, full grant history or wallet proof.',
                 deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(proof,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
