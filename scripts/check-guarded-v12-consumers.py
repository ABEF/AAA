"""Check a private guarded schema-3 graph and both unsigned configuration drafts.

Read four independently pinned files. No RPC, writer, signer, service, history
file, journal or mutation. This verifies consistency, never deployed identity.
"""
import argparse
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from frontend_api.service import Projection
from keeper import v12_profile as keeper
from zzz_ops import deployment_plan as D, opensea_drop as drop
from zzz_ops.abi import address

OBSERVER = runpy.run_path(str(ROOT / 'scripts/observe-fixed-artwork-mint.py'))
VERIFY = runpy.run_path(str(ROOT / 'rehearsal/v12-keeper/verify.py'))
RELEASE = 'e56d75b5fe036492986aaf85025b90c5828d2f454ea04bf08590b7ba8eebe437'
ROLE = {'handoff':'canonical', 'royalties':'royalty_rewards', 'budget':'migration_budget',
        'principal_exit':'migration', 'idle_compounding_budget':'migration_budget'}
INPUTS = {'bindings':drop.MAX_INPUT, 'manifest':drop.MAX_OUTPUT, 'backend':2**20, 'keeper':2**20}


def require(ok):
    if not ok:
        raise ValueError('Guarded consumer mismatch')


def check_consumers(plan, records, backend, worker):
    base = plan['policy_plan']
    require(base['build'] == D.GUARDED_BUILD_PROFILE and base['chain_id'] == 4663)
    records = dict(records, seadrop=dict(address=D.SEADROP, runtime_keccak256=D.SEADROP_HASH))

    def compare(key, target, pin):
        expected = records[ROLE.get(key, key)]
        require(address(target) == address(expected['address']) and
                pin.lower() == expected['runtime_keccak256'].lower())

    # Use real validators on the bare projection before any optional file
    # attachments. Never open a checkpoint, catalogue or predecessor here.
    require(not set(backend).intersection(('runtime_catalogue','history','predecessors','earnings_history')))
    reader = Projection(backend, rpc=object())
    require(reader.chain == 4663 and reader.accounting_version == 7 and
            reader.mint_integration_version == 3 and reader.canonical_schema == 12 and
            backend['royalty_reporting'] == {'schema':5, 'converter':None})
    anchor = base['observed_block']
    require(reader.start < anchor['number'] or
            reader.start == anchor['number'] and reader.start_hash == anchor['hash'].lower())
    require(reader.confirmations >= base['minimum_confirmations'] and
            type(worker.get('confirmations')) is int and worker['confirmations'] >= base['minimum_confirmations'])
    for key, contract in reader.contracts.items():
        compare(key, contract.address, contract.code_hash)
    native = reader.assets[D.ZERO]
    zzz = reader.assets[D.NATIVE['zzz']]
    require(native.symbol == 'ETH' and zzz.symbol == 'ZZZ' and
            zzz.decimals == int(base['lp_rewards']['zzz_decimals']))
    compare('zzz', zzz.address, zzz.code_hash)
    keeper.require_v12(worker)
    require(worker['chain_id'] == reader.chain and
            address(worker['sender']) == address(base['lp_rewards']['keeper']))
    for key, target in worker['contracts'].items():
        compare(key, target, worker['code_hashes'][key])
    compare('idle_compounding_budget', worker['idle_compounding_budget'],
            worker['code_hashes']['idle_compounding_budget'])
    hashes = keeper.source_hashes()
    require(D.sha(D.canonical(hashes)) == RELEASE)
    return dict(backend_contracts=len(reader.contracts), keeper_contracts=len(worker['contracts']),
                keeper_identity=keeper.keeper_identity(worker, sources=hashes),
                keeper_sources_sha256=RELEASE)


def check(bindings, manifest, backend, worker, capsule):
    require(bindings['policy_plan']['build'] == D.GUARDED_BUILD_PROFILE)
    VERIFY['verify'](ROOT, RELEASE)
    _, records, _ = OBSERVER['graph_inputs'](bindings, manifest, capsule)
    result = check_consumers(bindings, records, backend, worker)
    return dict(schema=1, build=D.GUARDED_BUILD_PROFILE, projected_contracts=39,
                immutable_words=1166, source_capsule_checked=True, **result,
                production_approved=False, configuration_adopted=False, deployment_verified=False,
                deployment_anchor_verified=False, operational_policy_verified=False,
                history_verified=False, rpc_performed=False, transaction_submitted=False)


def checked_input(pair, limit, decoder=D.decode):
    path, pin = pair
    with Path(path).open('rb') as stream:
        raw = stream.read(limit+1)
    require(len(raw) <= limit and D.sha(raw) == pin)
    return decoder(raw, limit)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, 'Invalid arguments. Supply private files and their independently reviewed digests.\n')


def main():
    parser = Parser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--source-capsule', type=Path, required=True)
    for name in INPUTS:
        parser.add_argument('--'+name, nargs=2, metavar=('PATH','SHA256'), required=True)
    args = parser.parse_args()
    stage = 'private inputs'
    try:
        values = [checked_input(getattr(args,name), limit, drop.decode)
                  for name,limit in INPUTS.items()]
        stage = 'release, graph or consumer identities'
        result = check(*values, args.source_capsule)
        result['input_sha256'] = {name:getattr(args,name)[1] for name in INPUTS}
        print(D.canonical(result).decode('utf-8'))
    except Exception:
        parser.exit(1, 'Guarded review refused at '+stage+'. Check private inputs offline.\n')


if __name__ == '__main__':
    main()
