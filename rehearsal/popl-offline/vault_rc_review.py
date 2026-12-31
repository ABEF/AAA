"""Cross-check RC1 unsigned consumers in an already verified private source capsule."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PROFILE = 'guarded-fixed-artwork-vault-rc1'
PIN = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
PRIOR = '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
COMPANION = '0dd82ebec0efd6da90ec4edb1fe94cc0a70dd9146d4418da13ea264d30fc021e'
CASES = {
    'request':'92aef23f09dffeb4bffb55e250dcbe1c48209453038dbe8a87605b15b029f476',
    'prior':'f724be0ac3d17c72977a41ce010bd410195937fed637b6034501958eda1e2db5',
    'population':'ab5422c59d33e98b8296a0885a6b040220f84e20cbfa6e2c1da9762cc1fa4033',
    'context':'5ebcb098407e6a13f7738a843aa8badf21cf3952011ccb40e30fa5905debe6b0',
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, pin):
    require(path.is_file() and path.resolve(strict=True)==path and path.stat().st_size<=2<<20,'Input path')
    body = path.read_bytes()
    require(hashlib.sha256(body).hexdigest()==pin,'Input changed')
    return body


def refuse(check, reason=None):
    try:
        check()
    except ValueError as exc:
        require(not reason or reason in str(exc),'Wrong refusal')
        return
    raise ValueError('Accepted obsolete binding')


def load(capsule):
    # This is a trusted lab build, never a package received from a caller.
    manifest = json.loads(pinned(capsule/'release/popl.json',PIN))
    companion = capsule/'scripts/check-v12-construction.py'
    pinned(companion,COMPANION)
    for name,pin in manifest['service_sha256'].items():
        pinned(capsule/name,pin)
    for f in capsule.rglob('*'):
        if f.suffix.lower() in ('.py','.pyd','.pyc','.zip','.dll','.so'):
            require(f==companion or f.relative_to(capsule).as_posix() in manifest['service_sha256'],
                    'Unexpected module')
    review = runpy.run_path(str(companion))
    review['load_release'](capsule)
    from zzz_ops import deployment_plan as D
    require(D.GUARDED_BUILD_PROFILE==PROFILE and D.ROOT==capsule,'Wrong tool checkout')
    return D


def plans(capsule, request, prior, old_capsule):
    from zzz_ops import deployment_plan as D, deployment_sequence as order, preseal_plan as policy
    from zzz_ops.operator_review import FixedArtworkCatalog
    opt = dict(build_profile=PROFILE,source_capsule=capsule)
    raw = request['constructor_input']
    seq = order.prepare(raw,request['bootstrap'],request['starting_nonce'],**opt)
    plan = seq['constructor_plan']
    require(plan['build_profile']==PROFILE and plan['expected_artwork']['canonical_schema']==12
            and plan['input_assignments_complete'] and plan['top_level_constructor_payloads_complete']
            and not plan['ready_for_submission'] and not plan['production_approved']
            and prior['input_file_sha256']==CASES['request']
            and seq['construction_order_sha256']==prior['construction_order_sha256']
            and len(seq['transactions'])==44 and len(plan['instances'])==39,'Constructor scope')
    late = {'g:Registry.activationAssets()':'activation_assets','g:NFT.royaltyRewards()':'royalty_rewards'}
    deferred,changed = [],[]
    build = D.Artifacts(**opt)
    previous = json.loads(pinned(old_capsule/'release/popl.json',PRIOR))
    before = old_capsule/'guarded-v12/compiler-output.json'
    require(before.stat().st_size<=D.MAX_BUILD,'Old stream too large')
    stream = before.read_bytes()
    require(D.sha(stream)==previous['compiler']['output_sha256'],'Old output mismatch')
    old = json.loads(stream)['contracts']
    for row in plan['instances']:
        code = row['full_initcode_hex']
        path, obj, _ = build.contract(row['contract'])
        args = [request['children'][late[v['source']]] if v['value'] is None else
                bytes.fromhex(v['value'][2:]) if v['type']=='bytes' else v['value']
                for v in row['arguments']]
        encoded = D.encode_constructor(row['constructor_types'],args)
        if code is None:
            deferred.append(row['role'])
        init = bytes.fromhex(obj['evm']['bytecode']['object']) + encoded
        reference = bytes.fromhex(old[path][row['contract']]['evm']['bytecode']['object']) + encoded
        expected = prior['instances'][row['role']]
        require(D.sha(reference)==expected['full_init_sha256'] and
                len(reference)==expected['full_init_bytes'] and
                len(init)==row['full_initcode_bytes']<=49152 and
                (code is None or bytes.fromhex(code[2:])==init),'Constructor or argument mismatch')
        if reference!=init:
            changed.append(row['role'])
            require(len(reference)==26083 and len(init)==25174,'Initcode size')
    require(changed==['vault'] and sorted(deferred)==['activation_entry','claim_router'],'Changed constructor set')
    preview = policy.example(profile=D.FIXED_ARTWORK_PROFILE)
    preview.update(constructor_input=raw,bootstrap=request['bootstrap'],
                   child_addresses={k:request['children'][k] for k in preview['child_addresses']})
    check = policy.prepare(preview,**opt)
    require(check['status']=='blocked_preview_missing_inputs' and check['missing_inputs'] and
            check['build_profile']==PROFILE and not check['configuration_inputs_complete'] and
            check['seal_boundary_review']['seal_calldata'] is None and
            all(check[k] is False for k in policy.FALSE_FLAGS),'Unsafe preseal preview')
    refuse(lambda:D.Artifacts(build_profile=PROFILE,source_capsule=old_capsule),'accepted_build_changed')
    refuse(lambda:FixedArtworkCatalog(old_capsule,guarded_only=True),'accepted_build_changed')
    catalog = FixedArtworkCatalog(capsule,guarded_only=True)
    require(catalog.source_snapshot_sha256==build.file_pins['BUILD.json'] and
            catalog.profile.startswith(PROFILE+'/'),'Operator binding')
    result = dict(constructor_inputs_checked=39,creation_change=changed,steps=len(seq['transactions']),
                  pending_getters=sorted(deferred),input_sha256=CASES['request'],
                  sequence_sha256=seq['manifest_sha256'],management_sha256=catalog.reference_sha256,
                  management_build=catalog.source_snapshot_sha256,
                  preseal_status=check['status'],missing=len(check['missing_inputs']),
                  stale_build_refusals=['constructor','operator'])
    return build,result


def synthetic(n):
    return '0x'+format(500000+n,'040x')


def fixture_inputs():
    # Historical test helpers change sys.path. Take only JSON examples from
    # a separate interpreter. No checkout service can enter this process.
    code = """
import json, sys, unittest
sys.path.insert(0,sys.argv[1])
from tests_python.test_fixed_mint_observation import V12Observation
from tests_python.test_v12_preparation import setup
fixture = V12Observation()
fixture.plan = dict(contracts={})
print(json.dumps([fixture.operating_plan(),setup(unittest.TestCase()).config]))
"""
    proc = subprocess.run([sys.executable,'-I','-B','-c',code,str(ROOT)],capture_output=True,
                          check=True,timeout=60)
    require(len(proc.stdout)<=1<<20,'Oversize fixture')
    return json.loads(proc.stdout)


def consumers(capsule, addresses, projected, previous):
    from keeper import v12_profile as keeper
    from zzz_ops import deployment_plan as D, opensea_drop as drop, preseal_plan as P
    cli = runpy.run_path(str(capsule/'scripts/check-guarded-v12-consumers.py'))
    obs = cli['OBSERVER']
    pins = dict(projected, **{k:v[1] for k,v in P.NATIVE_DEPENDENCIES.items()},seadrop=D.SEADROP_HASH)
    draft = obs['bindings_template']()
    draft.update(guardian=synthetic(1),sequencer=dict(address=D.ZERO,runtime_keccak256=None))
    sample,api = fixture_inputs()
    base = dict(obs['template'](), build=PROFILE,genesis_hash='0x'+'11'*32,minimum_confirmations=12,
        bootstrap=synthetic(2),governance=synthetic(3),mint_paused=True,protocol_paused=True,
        content_uri='ar://'+'A'*43+'/test/',observed_block=dict(number=50,hash='0x'+'33'*32,timestamp=50),
        sale_revision=2,helper_revision=7,mint_end_revision=1)
    base['contracts'].update(sample.pop('contracts'))
    base.update(sample)
    draft['policy_plan'] = base
    base['lp_rewards']['keeper'] = synthetic(4)
    records = base['contracts'] | draft['contracts']
    for k,row in records.items():
        row.update(address=addresses[k],runtime_keccak256=pins[k])
    source = drop.source_identity(source_capsule=capsule)
    manifest = drop.prepare(dict(
        schema=1,chain_id='4663',nft_contract=addresses['nft'],seadrop=D.SEADROP,
        seadrop_runtime_keccak256=D.SEADROP_HASH,creator_payout_address=synthetic(5),
        fee_bps='250',fee_recipient=synthetic(6),mint_price_wei='50000000000000000',
        public_wallet_limit='4',max_batch='4',allowed_payers=[synthetic(7)],
        team=[dict(address=synthetic(8),quantity='20')],allowlist=[synthetic(9)],
        team_window=dict(start='100',end='199'),allowlist_window=dict(start='200',end='299'),
        public_window=dict(start='300',end='399'),release_unused_team_to_public=False,
        review_notes_sha256='3'*64,source_sha256=source),source_capsule=capsule)
    base['manifest_review_hash'] = manifest['review_hash']
    api.update(chain_id=4663,confirmations=12,deployment_block=40,deployment_block_hash='0x'+'22'*32)
    api['assets'][1].update(address=addresses['zzz'],code_hash=pins['zzz'])
    for k,row in api['contracts'].items():
        role = cli['ROLE'].get(k,k)
        row.update(address=addresses[role],code_hash=pins[role])
    worker = dict(keeper.REQUIRED,chain_id=4663,confirmations=12,sender=synthetic(4),state_path='unused-synthetic',
        lock_path='unused-lock',health_path='unused-health',reviewed_for_live_use=False,
        contracts={k:addresses[cli['ROLE'].get(k,k)] for k in keeper.ROLES},
        code_hashes={k:pins[cli['ROLE'].get(k,k)] for k in keeper.ROLES},
        idle_compounding_budget=addresses['migration_budget'])
    worker['code_hashes']['idle_compounding_budget'] = pins['migration_budget']
    result = cli['check'](draft,manifest,api,worker,capsule)
    require(result['build']==PROFILE and result['projected_contracts']==39 and result['immutable_words']==1141
            and not any(result[k] for k in ('production_approved','configuration_adopted','deployment_verified',
                    'history_verified','rpc_performed','transaction_submitted')),'Projection scope')
    old_api,old_worker,old_plan = deepcopy(api),deepcopy(worker),deepcopy(draft)
    old_api['contracts']['vault']['code_hash'] = previous
    old_worker['code_hashes']['vault'] = previous
    old_record = old_plan['policy_plan']['contracts'] | old_plan['contracts']
    old_record['vault']['runtime_keccak256'] = previous
    refuse(lambda:cli['check_consumers'](draft,records,old_api,worker),'Guarded consumer mismatch')
    refuse(lambda:cli['check_consumers'](draft,records,api,old_worker),'Guarded consumer mismatch')
    refuse(lambda:obs['graph_inputs'](old_plan,manifest,capsule),'vault guarded runtime')
    prior_id = keeper.keeper_identity(old_worker,sources=keeper.source_hashes())
    require(prior_id!=result['keeper_identity'],'Keeper identity unchanged')
    filters = obs['history_filters'](draft,manifest,capsule)
    require(filters['authority_history']==[dict(address=addresses['access'])] and
            set(filters['module_history'][0]['address']) | {addresses['access']}==
            {addresses[key] for key in projected} and not filters['history_verified'] and
            not filters['sealing_authorized'],'Observation scope')
    return dict(result,stale_vault_refusals=['backend','keeper','graph'],synthetic_keeper_changed=True,
                history_targets=len(projected),synthetic_sale_source=source,sale_proofs=len(manifest['proofs']))


def main():
    cli = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('capsule','original','output',*CASES):
        cli.add_argument('--'+name,required=True,type=Path)
    opts = cli.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not opts.output.exists(),'Use -I -B and a new output')
    capsule = opts.capsule.resolve(strict=True)
    inputs = {k:json.loads(pinned(getattr(opts,k).absolute(),pin)) for k,pin in CASES.items()}
    D = load(capsule)
    from zzz_ops import guarded_v12
    build,construction = plans(capsule,inputs['request'],inputs['prior'],opts.original.resolve(strict=True))
    print('Constructor and management bindings matched',flush=True)
    addresses = inputs['context']['contracts']
    before = inputs['population']['runtime_keccak']
    projected = guarded_v12.project(build,addresses)
    require(len(projected)==39 and projected.keys()==before.keys() and
            [k for k in projected if projected[k]!=before[k]]==['vault'],'Runtime change set')
    result = consumers(capsule,addresses,projected,before['vault'])
    for name,mod in tuple(sys.modules.items()):
        if name.split('.')[0] in ('frontend_api','keeper','zzz_ops','indexer'):
            require(Path(mod.__file__).resolve().is_relative_to(capsule),'Unmatched service import '+name)
    report = dict(assembly_sha256=PIN,fixture_sha256=CASES,construction=construction,consumers=result,
                  synthetic_runtime_change=['vault'],synthetic_vault_keccak256=projected['vault'],
                  synthetic_projection_sha256=D.sha(D.canonical(projected)),sealing=False,
                  deployment=False,production_approved=False)
    with opts.output.open('xb') as f:
        f.write((json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    print('Matched candidate projections. Refused obsolete bindings.')


if __name__=='__main__':
    main()
