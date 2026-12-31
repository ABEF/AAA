"""Close the default RC1 receiver branch and reconcile all allocated principal. Private EVM only."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import labels, need, read, runner, sha

PRIOR = '57f722b0edb5662af7b59bc2c67989ccd230a4b4712fe03cd219f1037d982145'


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    prior = json.loads(read(a.fixture.parent/'result.json',PRIOR))
    branch = prior['observed']['candidate']
    need(prior['default_branch']['remaining_selected']==28, 'prior branch')
    seed = read(a.fixture/'private-genesis.json',branch['seed'])
    original = read(a.fixture/'test/Maximum.t.sol',prior['harness']).decode('ascii')
    read(a.fixture/'private-run.txt',branch['receipt'])
    read(HERE/'rc_receivers.py',prior['source'])
    template = (HERE/'rc_settle_deferred.sol.inc').read_bytes()
    seed_setup = original.split('    function testMaximum() public {',1)[1].split('        _defaults(ids);',1)[0]
    harness = (original[:original.index('    function configure(')] +
               original[original.index('    function _check('):original.index('    function _larger(')] +
               original[original.index('    function _unchanged('):original.index('    function testMaximum()')] +
               template.decode('ascii').replace('PRIOR_PIN',branch['values']['default ledger'])
               .replace('        RECREATE',seed_setup))
    need('setGasPolicy(' not in harness[harness.index('contract ExitWrapperTest'):], 'no policy changes')
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'deferred',seed,harness))
    for k in ('rights','before','default ledger'):
        need(obs[k]==branch['values'][k], 'branch continuity')
    need(obs['remaining ETH']==obs['remaining ZZZ']=='0', 'unpaid')
    need(int(obs['continuation distribution'])==982 and int(obs['continuation fallback'])==14,
         'wrong continuation')
    need(all(0<int(obs[k])<=19200000 for k in ('max continuation page','default mixed','single retry',
                                              'new holder','still deferred','settled replay')), 'frame budget')
    result = dict(script=sha(Path(__file__).read_bytes()),template=sha(template),harness=sha(harness.encode('ascii')),
                  prior=PRIOR, prior_harness=prior['harness'], state=branch['seed'],rc1_vault=prior['rc1_bound_vault'],
                  receipt=sha((a.output/'deferred/private-run.txt').read_bytes()),observed=obs,
                  payout_gas=180000, budget=24000000,distribution_padding_percent=25,
                  first_page=dict(initial_paid=4,retry_deferred=28,new_owner=14,owner_fallback=14),
                  remainder=dict(ids=968,batches=31),paid=1000,distribution=985,owner_fallback=15,
                  scope='Synthetic Ready state. Recreate exact first 4 payments and then reconcile every pair. '
                        'LP components and all royalty claims compared for first 32 only. Simulated holder cooperation '
                        'and transfer authority. Call frames do not establish cold gas or actual recipient compatibility.',
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print('Default-stipend deferred settlement complete')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('fixture','solc','forge','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    run(parser.parse_args())
