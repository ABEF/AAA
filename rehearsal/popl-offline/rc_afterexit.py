"""Close both RC1 legs, settle principal, then pay the same NFTs' continuing rewards."""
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
    base = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    fees = read(HERE/'rc_fees.sol.inc',FEES).decode('ascii')
    prior = read(a.fixture/'test/Maximum.t.sol',TRADE).decode('ascii')
    trader, = re.findall(r'vm.prank\((address\(uint160\(0x00[0-9a-fA-F]{40}\)\))\);\s+actor.moveTo',prior)
    template = (HERE/'rc_afterexit.sol.inc').read_bytes()
    keys = dict(vault='vault',access='access',nft='nft',positions='position_manager',
                liquidity='liquidity',rewards='rewards',royalty='royalty_rewards',fees='fees',zzz='zzz',
                stateView='state_view',actor='external_actor',migration='migration')
    constants = [f'Read constant {k}=Read(address(uint160(0x00{roles[v][2:]})));' for k,v in keys.items()]
    # Only import the pinned interfaces and independent book checks, not a previous scenario.
    inputs = base[:base.index('contract WalletCutover')]
    inputs = inputs.replace('interface Vm {','interface Vm {\n    function deal(address,uint256) external;')
    inputs += fees[fees.index('interface Checks'):fees.index('contract FeeReview')]
    books = base[base.index('    function funds'):base.index('    function ledger')]
    books += fees[fees.index('    function balance('):fees.index('    function principal()')]
    books += fees[fees.index('    function owed('):fees.index('    function payout(')]
    test = inputs+template.decode('ascii').replace('ADDRESS_CONSTANTS','\n    '.join(constants))
    test = test.replace('    BOOKS',books).replace('TRADER',trader)
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'afterexit',seed,test))
    need(obs['principal receipts']=='999' and obs['refusals']=='9','principal or guards')
    need(obs['paid ETH royalty']=='4504' and obs['paid token royalty']=='6007','ticket allocation')
    need(min(int(obs[k])for k in ('principal wei','principal ZZZ','LP wei','LP ZZZ'))>0,'empty balance')
    result = dict(script=sha(Path(__file__).read_bytes()),template=sha(template),roles=ROLES,
                  state=SEED,support=SUPPORT,fee_support=FEES,trader_fixture=TRADE,
                  receipt=sha((a.output/'afterexit/private-run.txt').read_bytes()),
                  harness=sha(test.encode('ascii')),observed=obs,physical_positions=2,
                  minted=1000,active=999,dormant=1,principal_batches=32,royalty_weight=1499,
                  scope='Synthetic local RC1. Two original royalty assets, LP ETH and ZZZ, one bucket. '
                  'Calls in one in-memory rehearsal, no real token qualification, provider, cold estimates, '
                  'wallet execution, service or transaction submissions.',
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print('RC1 post-exit continuity passed',obs)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
