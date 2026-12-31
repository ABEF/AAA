"""Cross-check an unsigned RC1 setup against its reviewed schema-3 graph. No RPC.

Run only from a reviewed checkout with a private, immutable RC1 assembly.
All arguments refer to local files. Prints digests and counts, never calldata.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys

HELPER = '1affee5f57d773928dc3fac70de60fc034fd1be1d954128ea6045d27f47b791b'
BUILD = 'guarded-fixed-artwork-vault-rc1'
FAMILIES = ('dual_usd', 'fixed_zzz', 'lp_asset', 'migration_zzz', 'execution_sources',
            'native_pools', 'routes', 'confirmation', 'artwork', 'seadrop_terms',
            'seadrop_upstream', 'mint_end')


class Refusal(ValueError):
    """Only constant stage labels are safe to display."""


def check(ok, stage):
    if not ok:
        raise Refusal(stage)


def bounded(path, limit):
    check(not path.is_symlink() and path.is_file(), 'private file')
    with path.open('rb') as file:
        data = file.read(limit + 1)
    check(0 < len(data) <= limit, 'file size')
    return data


def load(capsule):
    check(sys.flags.isolated and sys.dont_write_bytecode, 'use -I -B')
    helper = Path(__file__).with_name('vault_rc_review.py')
    check(hashlib.sha256(bounded(helper, 65536)).hexdigest() == HELPER, 'RC1 helper')
    D = runpy.run_path(str(helper))['load'](capsule)
    check(D.GUARDED_BUILD_PROFILE == BUILD, 'RC1 assembly')
    observer = runpy.run_path(str(capsule / 'scripts/observe-fixed-artwork-mint.py'))
    return D, observer


def reconcile(D, source, plan, graph, addresses, sale, nonce):
    """Compare separately valid reviews. Scope is fresh, unchanged bootstrap inputs."""
    from zzz_ops import deployment_sequence as seq, preseal_plan as P
    check(plan['build_profile'] == BUILD and plan['offline_only'] is True and
          plan['configuration_inputs_complete'] is True and not plan['missing_inputs'] and
          all(plan[k] is False for k in P.FALSE_FLAGS) and
          plan['seal_boundary_review']['seal_calldata'] is None, 'incomplete offline review')
    c = source['constructor_input']
    base = graph['policy_plan']
    settings = source['settings']
    check(base['mint_paused'] is True and base['protocol_paused'] is True and
          base['mint_end_revision'] > 0 and
          base['observed_block']['timestamp'] < int(sale['mint_config']['teamStart']),
          'closed before TEAM')
    check(plan['bootstrap'] == D._address(base['bootstrap']), 'bootstrap')
    actual = dict(governance=base['governance'], guardian=graph['guardian'],
                  keeper=base['lp_rewards']['keeper'], sequencer=graph['sequencer']['address'])
    check(all(c['inputs'][k] == D._address(v, zero=k=='sequencer') for k,v in actual.items()),
          'constructor roles')
    derived = seq.derive(plan['bootstrap'], nonce, profile=D.FIXED_ARTWORK_PROFILE)
    check(c['planned_addresses'] == derived['predicted_addresses'], 'direct CREATE order')
    roles = {**c['planned_addresses'], **source['child_addresses']}
    check(len(roles) == 37 and all(v and addresses[k] == v for k,v in roles.items()),
          'top and helper inventory')
    check(len(plan['seal_boundary_review']['constructor_boundaries']) == 39, 'instance inventory')
    check(settings['artwork']['content_uri'] == base['content_uri'], 'artwork directory')
    check(settings['routes']['conversion_enabled'] is base['lp_rewards']['converter_enabled'] and
          plan['unchanged_constructor_defaults']['conversion_loss_bps'] == base['lp_rewards']['conversion_loss_bps'],
          'LP converter policy')
    # Reconstruct the fresh policy from constructor values and the one optional
    # gas edit. These projected arguments are not evidence of actual event history.
    from zzz_ops import v12_policy_history as policy
    events = []
    if 'royalty_balance_policy' in source:
        gas = source['royalty_balance_policy']
        tag = D.keccak256(b'RoyaltyBalanceGasConfigured(uint32,uint64,bytes32)')
        fields = (int(gas['balanceGas']), 2, int(gas['reviewHash'], 16))
        events.append(dict(address=addresses['protocol_policy'], topics=['0x'+tag.hex()],
                           data='0x'+''.join(format(v, '064x') for v in fields)))
    try:
        policy.verify(events, addresses, base, sale, c['inputs']['mint_recipient'])
    except ValueError as exc:
        raise Refusal('fresh Policy2 terms and revisions') from exc
    check(not plan['explicit_operating_stops'], 'explicit operating stops')
    # Inert data contracts also have addresses. They cannot accept safe mints or act as payers.
    request = sale['request']
    participants = {r['address'] for r in request['team']} | set(request['allowlist']) | set(request['allowed_payers'])
    check(participants.isdisjoint(addresses.values()), 'sale participant and contract overlap')
    feeds = [policy[side]['source'] for policy in settings['dual_usd'].values()
             for side in ('primary', 'secondary')]
    check(set(feeds).isdisjoint(addresses.values()) and len(set(feeds)) == 4,
          'price feed address overlap')
    steps = plan['steps']
    check([s['id'] for s in steps] == ['configure:'+n for n in FAMILIES], 'ordered families')
    done = set()
    for s in steps:
        check(s['inputs_prepared'] is True and set(s['requires']) <= done, 'configuration dependencies')
        done.add(s['id'])
    counts = {s['id']:len(s['calls']) for s in steps}
    check(base['mint_end_revision'] == counts['configure:mint_end'] == 1 and
          base['helper_revision'] == counts['configure:seadrop_terms'] + counts['configure:seadrop_upstream'],
          'sale revisions')
    calls = [call for s in steps for call in s['calls']] + plan['optional_royalty_balance_policy']['calls']
    check(all(call['to'] == addresses[call['target_role']] and call['from'] == plan['bootstrap']
              and call['value'] == '0' and call['authority_verified'] is False
              and call['calldata'] for call in calls), 'setup targets')
    return len(calls)


def review(opts):
    capsule = opts.source_capsule.resolve(strict=True)
    D, observer = load(capsule)
    from zzz_ops import opensea_drop as drop, preseal_plan as P
    files = [(opts.input, D.MAX_INPUT), (opts.review, D.MAX_OUTPUT),
             (opts.bindings, drop.MAX_INPUT), (opts.manifest, drop.MAX_OUTPUT)]
    raw, prepared, bindings, proof = data = [bounded(*pair) for pair in files]
    source = P.validate(D.decode(raw), profile=D.FIXED_ARTWORK_PROFILE)
    terms = source['settings']['seadrop_terms']
    check(terms and Path(terms['artifact_path']).absolute() == opts.manifest.absolute() and
          terms['artifact_sha256'] == D.sha(proof), 'sale artifact path and digest')
    plan = P.prepare(source, build_profile=BUILD, source_capsule=capsule)
    check(D.render(plan) == prepared, 'unsigned review bytes')
    graph = drop.decode(bindings)
    sale = drop.decode(proof, drop.MAX_OUTPUT)
    addresses, _, _ = observer['graph_inputs'](graph, sale, capsule)
    calls = reconcile(D, source, plan, graph, addresses, sale, opts.starting_nonce)
    check(all(bounded(*pair) == original for pair,original in zip(files, data, strict=True)), 'input drift')
    return dict(build=BUILD, review_sha256=D.sha(prepared), bindings_sha256=D.sha(bindings),
                input_sha256=D.sha(raw), sale_sha256=D.sha(proof), starting_nonce=opts.starting_nonce,
                families=len(FAMILIES), calls=calls, projected_contracts=39, inputs_matched=True,
                history_verified=False, rpc_performed=False, ready_for_submission=False,
                production_approved=False, sealing_authorized=False)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refusal('arguments')


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    for name in ('source-capsule', 'input', 'review', 'bindings', 'manifest'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--starting-nonce', required=True)
    try:
        result = review(parser.parse_args())
    except Refusal as exc:
        sys.exit('RC1 offline comparison refused at '+str(exc)+'.')
    except Exception:
        sys.exit('RC1 offline comparison refused. Verify the release, private inputs and graph.')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
