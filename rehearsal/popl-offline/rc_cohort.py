"""RC1 empty opening with a currency fault, late membership and partial allocation."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, read, need, labels, runner, sha

SEED = '746cd539f8d20554d0b0233cb36df863a4a0f1f7f2590418299207d42aef10ce'
MODEL = '36ed33d8bd817e5e6456b66c125f74c54f14c74ccb6488ba482ec5f120910052'


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    names = dict(access='access',nft='nft',vault='vault',entry='activation_entry',drop='seadrop',
                 coin='currency_0',roy='royalty_rewards',pools='pools',policy='protocol_policy',
                 viewV4='state_view',ethA='eth_feed_a',ethB='eth_feed_b',zzzA='zzz_feed_a',zzzB='zzz_feed_b')
    bindings = ['Check constant '+key+'=Check(address(uint160(0x00'+roles[role][2:]+')));'
                for key,role in names.items()]
    template = read(HERE/'rc_cohort.sol.inc',MODEL)
    source = template.decode('ascii').replace('GRAPH','\n    '.join(bindings))
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'cohort',seed,source))
    need(obs=={'first partial':'9','ETH paid':'27','token paid':'24','refusals':'6'},'Payout checks')
    result = dict(state=SEED,roles=ROLES,harness=sha(source.encode('ascii')),template=MODEL,observed=obs,
                  script=sha(Path(__file__).read_bytes()),receipt=sha((a.output/'cohort/private-run.txt').read_bytes()),
                  minted=20,opening_count=0,activation_seconds_after_cutoff=[0,1,2],weights=[2,1,3],
                  payout_wei=[16,5,6],payout_token_raw=[10,5,9],orphaned_after=[0,0],liabilities_after=[0,0],
                  scope='Synthetic local RC1 pre-mint graph. Partial public sale, ETH and one lab ERC20. '
                        'No production token, fee, marketplace, live liquidity or service qualification.',
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('fixture','roles','forge','solc','output'):
        cli.add_argument('--'+arg,type=Path,required=True)
    main(cli.parse_args())
