"""Offline guarded V12 integration. Supply only the pinned private fixture files."""
import argparse
import json
from pathlib import Path
import runpy
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from zzz_ops import deployment_plan as D, deployment_sequence as S, preseal_plan as P, opensea_drop as drop
from keeper import v12_profile as keeper
from tests_python.test_v12_preparation import setup
from tests_python.test_fixed_mint_observation import V12Observation

CLI = runpy.run_path(str(ROOT / 'scripts/check-guarded-v12-consumers.py'))
OBS = CLI['OBSERVER']
PINS = dict(
    request='92aef23f09dffeb4bffb55e250dcbe1c48209453038dbe8a87605b15b029f476',
    prior='f724be0ac3d17c72977a41ce010bd410195937fed637b6034501958eda1e2db5',
    graph='ab5422c59d33e98b8296a0885a6b040220f84e20cbfa6e2c1da9762cc1fa4033',
    context='5ebcb098407e6a13f7738a843aa8badf21cf3952011ccb40e30fa5905debe6b0')
PROFILE = D.GUARDED_BUILD_PROFILE


def need(ok):
    if not ok:
        raise AssertionError('Guarded qualification stopped')


def refuse(fn, match=None):
    try:
        fn()
    except ValueError as exc:
        if match is not None:
            need(match in str(exc))
        return
    raise AssertionError('Expected refusal')


def constructors(capsule, request, prior):
    options = dict(build_profile=PROFILE, source_capsule=capsule)
    source = request['constructor_input']
    deployer, nonce = request['bootstrap'], request['starting_nonce']
    seq = S.prepare(source, deployer, nonce, **options)
    plan = seq['constructor_plan']
    need(plan['build_profile'] == PROFILE and plan['expected_artwork']['canonical_schema'] == 12
         and plan['input_assignments_complete'] and plan['top_level_constructor_payloads_complete']
         and not plan['ready_for_submission'] and not plan['production_approved']
         and prior['input_file_sha256'] == PINS['request']
         and seq['construction_order_sha256'] == prior['construction_order_sha256']
         and len(seq['transactions']) == 44 and len(plan['instances']) == 39)
    resolved = {'g:Registry.activationAssets()':'activation_assets', 'g:NFT.royaltyRewards()':'royalty_rewards'}
    deferred = []
    build = D.Artifacts(**options)
    for row in plan['instances']:
        code = row['full_initcode_hex']
        if code is None:
            # Only the independent private fixture supplies these identities.
            # The operational planner must keep both getter values unresolved.
            deferred.append(row['role'])
            args = [request['children'][resolved[v['source']]] if v['value'] is None else v['value']
                    for v in row['arguments']]
            code = build.contract(row['contract'])[1]['evm']['bytecode']['object']
            init = bytes.fromhex(code) + D.encode_constructor(row['constructor_types'], args)
        else:
            init = bytes.fromhex(code[2:])
        expected = prior['instances'][row['role']]
        need(D.sha(init) == expected['full_init_sha256'] and len(init) == expected['full_init_bytes'])
    need(sorted(deferred) == ['activation_entry', 'claim_router'])
    preview = P.example(profile=D.FIXED_ARTWORK_PROFILE)
    preview.update(constructor_input=source, bootstrap=deployer,
                   child_addresses={k:request['children'][k] for k in preview['child_addresses']})
    check = P.prepare(preview, **options)
    need(check['status'] == 'blocked_preview_missing_inputs' and check['missing_inputs']
         and check['build_profile'] == PROFILE and not check['configuration_inputs_complete']
         and check['seal_boundary_review']['seal_calldata'] is None
         and all(check[k] is False for k in P.FALSE_FLAGS))
    refuse(lambda: D.Artifacts(build_profile=PROFILE), 'guarded_capsule_required')
    refuse(lambda: D.Artifacts(build_profile=D.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=capsule),
           'unexpected_source_capsule')
    refuse(lambda: S.prepare(dict(source, inputs=dict(source['inputs'],keeper=deployer)), deployer, nonce,
                             **options), 'deployer_is_keeper')
    refuse(lambda: P.prepare(dict(preview,bootstrap=source['inputs']['keeper']), **options),
           'preseal_bootstrap_is_keeper')
    conflict = dict(source,inputs=dict(source['inputs'],keeper=source['inputs']['governance']))
    refuse(lambda: D.prepare(conflict, **options), 'keeper_authority_collision')
    return dict(constructor_matches=39, order_matches=True, calls_planned=len(seq['transactions']),
                planner_getters_pending=sorted(deferred), preseal_status=check['status'],
                preseal_missing_count=len(check['missing_inputs']), refusals=5)


def synthetic(i):
    return '0x'+format(500000+i, '040x')


def consumers(capsule, ctx, info, *, filters_only=False):
    # Reuse actual prior guarded runtime hashes and exact addresses. Supply
    # independent synthetic authority and sale settings for OFFLINE checks.
    # No claim that the fixture has these grants or production dependencies.
    a = ctx['contracts']
    need(len(info['runtime_keccak']) == 39 and all(a[k] == v for k,v in D.NATIVE.items()))
    pins = dict(info['runtime_keccak'], **{k:v[1] for k,v in P.NATIVE_DEPENDENCIES.items()},
                seadrop=D.SEADROP_HASH)
    draft = OBS['bindings_template']()
    draft.update(guardian=synthetic(1),sequencer=dict(address=D.ZERO, runtime_keccak256=None))
    base = OBS['template']()
    base.update(build=PROFILE, genesis_hash='0x'+'11'*32, minimum_confirmations=12,
                bootstrap=synthetic(2), governance=synthetic(3), mint_paused=True, protocol_paused=True,
                content_uri='ar://'+'A'*43+'/test/', observed_block=dict(number=50, hash='0x'+'33'*32, timestamp=50),
                sale_revision=2, helper_revision=7, mint_end_revision=1)
    f = V12Observation()
    f.plan = base
    draft['policy_plan'] = base = f.operating_plan()
    base['lp_rewards']['keeper'] = synthetic(4)
    for k,row in (base['contracts'] | draft['contracts']).items():
        row.update(address=a[k], runtime_keccak256=pins[k])
    manifest = drop.prepare(dict(
        schema=1, chain_id='4663', nft_contract=a['nft'], seadrop=D.SEADROP,
        seadrop_runtime_keccak256=D.SEADROP_HASH, creator_payout_address=synthetic(5),
        fee_bps='250', fee_recipient=synthetic(6), mint_price_wei='50000000000000000',
        public_wallet_limit='4', max_batch='4', allowed_payers=[synthetic(7)],
        team=[dict(address=synthetic(8), quantity='20')], allowlist=[synthetic(9)],
        team_window=dict(start='100', end='199'), allowlist_window=dict(start='200', end='299'),
        public_window=dict(start='300', end='399'), release_unused_team_to_public=False,
        review_notes_sha256='3'*64, source_sha256=drop.source_identity(source_capsule=capsule)),
        source_capsule=capsule)
    base['manifest_review_hash'] = manifest['review_hash']
    if filters_only:
        scope = OBS['history_filters'](draft, manifest, capsule)
        authority, modules = scope['authority_history'],scope['module_history']
        need(authority == [dict(address=a['access'])] and len(modules) == 2
             and set(modules[0]['address']) | {a['access']} == {a[k] for k in info['runtime_keccak']}
             and modules[1]['address'] == D.SEADROP and scope['history_verified'] is False
             and scope['production_approved'] is False and scope['sealing_authorized'] is False)
        return dict(authority_targets=1, module_targets=len(modules[0]['address']),
                    topic_count=len(modules[0]['topics'][0]), nft_keyed_seadrop=True, history_verified=False)
    api = setup(unittest.TestCase()).config
    api.update(chain_id=4663,confirmations=12, deployment_block=40, deployment_block_hash='0x'+'22'*32)
    api['assets'][1].update(address=a['zzz'],code_hash=pins['zzz'])
    for k,record in api['contracts'].items():
        role = CLI['ROLE'].get(k,k)
        record.update(address=a[role],code_hash=pins[role])
    worker = dict(keeper.REQUIRED, chain_id=4663, confirmations=12, sender=synthetic(4), state_path='unused-synthetic',
                  lock_path='unused-lock', health_path='unused-health', reviewed_for_live_use=False,
                  contracts={k:a[CLI['ROLE'].get(k,k)] for k in keeper.ROLES},
                  code_hashes={k:pins[CLI['ROLE'].get(k,k)] for k in keeper.ROLES},
                  idle_compounding_budget=a['migration_budget'])
    worker['code_hashes']['idle_compounding_budget'] = pins['migration_budget']
    result = CLI['check'](draft, manifest, api, worker, capsule)
    need(result['projected_contracts'] == 39 and not result['production_approved'])
    records = base['contracts'] | draft['contracts']
    changed = '0x' + '99'*32
    checks = 0
    for target, path in [(api,('contracts',key,'code_hash')) for key in ('liquidity','lp_position_executor')] + [
        (worker,('code_hashes',key)) for key in ('liquidity','lp_position_executor','idle_compounding_budget')] + [
        (api,('assets',1,'code_hash')), (worker,('sender',)), (worker,('keeper_release',))]:
        node = target
        for key in path[:-1]:
            node = node[key]
        old = node[path[-1]]
        node[path[-1]] = synthetic(2) if path == ('sender',) else 11 if path == ('keeper_release',) else changed
        refuse(lambda: CLI['check_consumers'](draft,records,api,worker))
        node[path[-1]] = old
        checks += 1
    for item in (dict(api,deployment_block=51), dict(api,deployment_block=50), dict(api,confirmations=11)):
        refuse(lambda: CLI['check_consumers'](draft,records,item,worker))
        checks += 1
    refuse(lambda: CLI['check_consumers'](draft,records,api,dict(worker,confirmations=11)))
    checks += 1
    for key in ('lp_position_executor','pool_manager'):
        old = records[key]['runtime_keccak256']
        records[key]['runtime_keccak256'] = changed
        refuse(lambda: OBS['graph_inputs'](draft,manifest,capsule), key+' guarded')
        records[key]['runtime_keccak256'] = old
        checks += 1
    return dict(result, drift_refusals=checks, sale_proofs=len(manifest['proofs']))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--capsule',type=Path,required=True)
    cli.add_argument('--filters-only',action='store_true')
    for name in PINS:
        cli.add_argument('--'+name,required=True)
    args = cli.parse_args()
    inputs = {k:CLI['checked_input']((getattr(args,k),v), 2**20) for k,v in PINS.items()}
    result = dict(fixture_sha256=PINS)
    if not args.filters_only:
        result['construction'] = constructors(args.capsule,inputs['request'],inputs['prior'])
    result['filters' if args.filters_only else 'readers'] = consumers(
        args.capsule,inputs['context'],inputs['graph'],filters_only=args.filters_only)
    print(json.dumps(result,sort_keys=True))
