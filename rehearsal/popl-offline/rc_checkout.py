"""RC1 synthetic public checkout rollback, fee recipient turnover and inclusive end."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, read, need, labels, runner, sha

SEED = '746cd539f8d20554d0b0233cb36df863a4a0f1f7f2590418299207d42aef10ce'
MODEL = '74b53524547d23fcf7d32208c9d043d0c00dba33676f59f574cda5690835f300'


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    names = dict(access='access',nft='nft',vault='vault',drop='seadrop',
                 royalties='royalty_rewards',book='seadrop_mint')
    bindings = ['Check constant '+key+'=Check(address(uint160(0x00'+roles[role][2:]+')));'
                for key,role in names.items()]
    template = read(HERE/'rc_checkout.sol.inc',MODEL)
    source = template.decode('ascii').replace('GRAPH','\n    '.join(bindings))
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'checkout',seed,source))
    need(obs=={'original fee wei':'5000000000000000','new fee wei':'20000000000000000',
               'creator wei':'225000000000000000','issued':'5','refused':'7'},'Settlement')
    result = dict(state=SEED,roles=ROLES,harness=sha(source.encode('ascii')),template=MODEL,observed=obs,
                  script=sha(Path(__file__).read_bytes()),receipt=sha((a.output/'checkout/private-run.txt').read_bytes()),
                  fee_bps=1000,unit_price_wei='50000000000000000',last_success_seconds_from_end=0,
                  refusals=['third ERC721 callback','platform fee receiver','mint pause','stale recipient',
                            'one wei short','one wei excess','one second after end'],
                  scope='Synthetic local RC1 PUBLIC only. One original fee and four replacement fees. '
                        'No live platform or fee approval, gas estimate, real wallet or presale proof.',
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('fixture','roles','forge','solc','output'):
        cli.add_argument('--'+arg,type=Path,required=True)
    main(cli.parse_args())
