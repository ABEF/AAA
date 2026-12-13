"""New structural and input drift controls. Reuse earlier constructor observations as controls only."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review as R
from review import D, seq, archive, need, read, sha, ROOT, PROFILE

PROJECTED = '21488fc1d671e5b973cf08c4241a1da66385cdd5381a1e8104925effadc8d888'


def exercise(build, attempt):
    archived, plan, index = archive._archive(attempt)
    saved = json.loads(read(attempt / 'bindings.json', index['private_capture_sha256']['bindings.json']))
    request = dict(review_profile=PROFILE, bootstrap=plan['inputs']['governance'], starting_nonce='0',
                   constructor_input=plan, children={r['role']:r['address'] for r in archived if r['role'] in R.CHILDREN})
    result, observations = R.review(request, build)
    need(result['provisional_graph_sha256'] == PROJECTED, 'Unexpected guarded projection')
    want = {(role, sig, args): value for role, sig, args, value in observations}
    for actual in saved:
        key = actual['role'], actual['signature'], tuple(actual.get('arguments', ()))
        need(actual['actual'] == want.pop(key), 'Archived binding control differs')
    need(not want and len(saved) == 124, 'Missing binding')
    changed = []
    for row in archived:
        init = bytes.fromhex(row['create_proof']['input'][2:])
        if sha(init) != result['instances'][row['role']]['full_init_sha256']:
            changed.append(row['role'])
    need(set(changed) == archive.PAIR, 'Unexpected constructor change')
    # Change the bootstrap, not the governance key. Crossing 127 tests varying
    # RLP lengths; no factory nonce prediction. Use separate synthetic children.
    other = deepcopy(request)
    fake = lambda label: '0x' + sha(('isolated:' + label).encode())[-40:]
    other.update(bootstrap=fake('creator'), starting_nonce='127', children={k: fake(k) for k in R.CHILDREN})
    new = other['constructor_input']
    new['planned_addresses'] = seq.derive(other['bootstrap'], '127', profile=R.V12)['predicted_addresses']
    prefix = 'ar://' + 'X'*43 + '/'
    new['inputs']['base_uri'] = prefix + 'y'*(4095 - len(prefix)) + '/'
    varied, reads = R.review(other, build)
    addresses = new['planned_addresses'] | other['children']
    access = {sig:value for role, sig, _, value in reads if role == 'access'}
    need(not varied['bootstrap_equals_governance'] and
         access['bootstrap()'] == '0x' + R.word(other['bootstrap']).hex() and
         access['governance()'] == '0x' + R.word(plan['inputs']['governance']).hex(), 'Separate role proof')
    for role, row in varied['instances'].items():
        old = result['instances'][role]
        need(row['full_init_bytes'] - old['full_init_bytes'] == (4032 if role == 'nft' else 0),
             'Dynamic constructor size')
        if role in archive.PAIR:
            need(row['projected_runtime_sha256'] != old['projected_runtime_sha256'], 'Stale LP pin')
    failed = {}
    def reject(label, operation, reason):
        try:
            operation()
        except ValueError as exc:
            need(str(exc) == reason, 'Wrong refusal for ' + label + ': ' + str(exc))
            failed[label] = reason
            return
        raise ValueError('Accepted ' + label)

    def wrong(path, value):
        query = deepcopy(other)
        current = query
        for key in path.split('.')[:-1]:
            current = current[key]
        current[path.split('.')[-1]] = value
        return lambda: R.context(query)

    collision = 'Duplicate or conflicting child, authority or dependency address'
    for label, path, value, reason in [
        ('frozen profile', 'review_profile', D.FIXED_ARTWORK_BUILD_PROFILE, 'Separate guarded profile required'),
        ('unresolved child', 'children.royalty_rewards', None, 'invalid_address'),
        ('duplicate child', 'children.activation_entry', addresses['lp_position_executor'], collision),
        ('child aliases issuer', 'children.activation_entry', other['bootstrap'], collision),
        ('child aliases top', 'children.claim_router', addresses['nft'], collision),
        ('child aliases Permit2', 'children.royalty_factory', new['inputs']['permit2'], collision),
        ('child aliases keeper', 'children.activation_assets', new['inputs']['keeper'], collision),
        ('keeper aliases governance', 'constructor_input.inputs.keeper', new['inputs']['governance'],
         'Keeper separation required for this review'),
        ('URI too long', 'constructor_input.inputs.base_uri', new['inputs']['base_uri'] + '/', 'invalid_uri'),
        ('unresolved governance', 'constructor_input.inputs.governance', None, 'Missing constructor input'),
        ('nonce drift', 'starting_nonce', '128', 'Top-level addresses must match reviewed direct EOA order'),
        ('wrong chain', 'constructor_input.chain_id', '1', 'wrong_chain_profile'),
        ('extra field', 'deploy', True, 'input_shape'),
    ]:
        reject(label, wrong(path, value), reason)

    original, mapping, identity = build
    def changed_object(where, mutate):
        contracts = {**original}
        path = 'src/ZZZLPPositionExecutor.sol'
        contracts[path] = deepcopy(original[path])
        code = contracts[path]['ZZZLPPositionExecutor']['evm'][where]
        code['object'] = mutate(code['object'])
        return lambda: R.review(other, (contracts, mapping, identity))

    reject('one byte runtime drift', changed_object('deployedBytecode', lambda raw:
           format(int(raw[:2], 16) ^ 1, '02x') + raw[2:]), 'Guarded runtime template')
    reject('oversize child constructor', changed_object('bytecode', lambda raw: raw + '00'*49152),
           'Exact constructor or runtime size refused')
    # Previous build has a valid independent identity but cannot pass this profile.
    prior = D.trusted_build(archive.PROFILE)
    frozen = ROOT / prior['directory'] / 'compiler-output.json.gz'
    need(sha(archive._unpack(read(frozen, prior['files'][frozen.name], archive.MAX))) != R.OUTPUT,
         'Unchanged frozen output')
    return dict(control_projection=result, historical_constructor_deltas=sorted(changed),
                archived_binding_value_matches=len(saved), guarded_constructors_rerun=False,
                synthetic_distinct_bootstrap=varied, refusals=failed, frozen_output_reusable=False,
                deployment_profile_admitted=False, production_approved=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('attempt', 'build', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    opt = parser.parse_args()
    checks = exercise(R.authenticate(opt.build.resolve(strict=True)), opt.attempt.resolve(strict=True))
    D.write_exclusive(opt.output, (json.dumps(checks, indent=2, sort_keys=True) + '\n').encode())
    print(PROFILE, len(checks['refusals']), 'drift checks passed')
