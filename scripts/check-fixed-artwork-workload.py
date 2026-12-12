"""Reconcile V12 callable/AST coverage obligations without reinterpreting V10 evidence."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import deployment_plan as deploy

ROOT = deploy.ROOT
W = runpy.run_path(str(ROOT / 'scripts/build-workload-inventory.py'))
A = runpy.run_path(str(ROOT / 'scripts/prepare-fixed-artwork-source.py'))
require, read = W['require'], W['bounded_read']
encode, sha = W['canonical'], W['digest']
PLAN = 'bcd24c7238177b91aee6c8290c87bb4e3fc79adf60856b439c570903c77ecefb'
DELTA = '809fc39b5b963f607cafd44e200ab433310ed0ba7b806d4fddadc59e7b9a12fb'
LIBRARY = 'src/libraries/ZZZFixedArtwork.sol'
RENAMES = {name + '(uint256)' for name in ('colorOf','paletteOf','rarityOf','patternOf','traitsReady')}


def callables(abi):
    rows = [r for r in abi if r['type'] in ('function','constructor','receive','fallback')]
    result = {W['abi_identity'](r): r for r in rows}
    require(len(result) == len(rows), 'Duplicate callable')
    return result


def compare(name, before, current, notes):
    delta = {'added': [], 'removed': [], 'parameter_renamed': []}
    for key in sorted(before.keys() | current.keys()):
        old, new = before.get(key), current.get(key)
        if old == new:
            continue
        kind, sig = key
        require(kind == 'function' and name in ('ZZZNFT', 'ZZZProtocolPolicy'), 'Unexpected interface drift')
        if old and new:
            require(name == 'ZZZNFT' and sig in RENAMES and
                    dict(old, inputs=[dict(old['inputs'][0], name='id')]) == new, 'Changed retained ABI')
            field = 'parameter_renamed'
        else:
            field = 'added' if new else 'removed'
        require(f'`{sig}`' in notes, 'Undocumented ABI difference: ' + sig)
        delta[field].append(sig)
    return delta


def build(capsule):
    start = time.monotonic()
    require(capsule.is_dir(), 'Missing source capsule')
    manifest = A['load_manifest']()
    for row in manifest['files']:
        require(sha(A['read_file'](capsule.resolve(), row['path'])) == row['sha256'], 'Capsule mismatch')
    art = deploy.Artifacts(build_profile=deploy.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=capsule)
    plan_raw = read(ROOT / 'docs/WORKLOAD_PLAN.json', W['MAX_PLAN_BYTES'])
    notes = read(ROOT / 'profiles/fixed-artwork/FUNCTIONS.md', W['MAX_REFERENCE_BYTES'])
    require(sha(plan_raw) == PLAN and sha(notes) == DELTA, 'Unreviewed workload plan or V12 reference')
    plan = W['decode_json'](plan_raw, 'workload plan')
    # Main's catalogue describes the compact V11 peer. Compare with the
    # exact V10 parent used by this overlay, including its original file pin.
    raw = W['git']('show', A['BASE_REVISION'] + ':docs/function-reference.json')
    require(len(raw) <= W['MAX_REFERENCE_BYTES'] and sha(raw) == plan['function_reference']['sha256'],
            'Unreviewed source catalogue')
    reference = W['decode_json'](raw, 'catalogue')
    # Reuse ownership of unchanged families only. The V10 mint test scenarios
    # (VRF in particular) cannot establish V12 behavior.
    groups, owners = {LIBRARY: ['mint_draw']}, {}
    for family in plan['families']:
        for path in family['sources']:
            groups.setdefault(path, []).append(family['id'])
        for name in family['contracts']:
            require(name not in owners, 'Duplicated family')
            owners[name] = family['id']
    sources = {p: h for p,h in art.source_pins.items() if p.startswith('src/')}
    require(set(sources) == set(groups), 'Unassigned project source')
    bodies = {p: art.input['sources'][p]['content'].encode() for p in sources}
    definitions, modifiers, bodyless = W['solidity_definitions'](art.output, sources, groups, bodies, start)
    graph = {(p,n) for p in sources for n,c in art.output['contracts'][p].items()
             if c['evm']['bytecode']['object']}
    internal = {(x['source'], x['contract']) for x in reference['excluded_objects']}
    internal.add((LIBRARY, 'ZZZFixedArtwork'))
    for p,n in internal:
        require(not callables(art.output['contracts'][p][n]['abi']), 'Internal contract exposes a callable')
    require(graph == internal | {(c['source'], c['name']) for c in reference['contracts']},
            'Concrete contract set changed')
    changes, contracts, counts = {}, {}, Counter()
    for item in reference['contracts']:
        name, path = item['name'], item['source']
        require(name not in contracts and owners[name] in groups[path], 'Contract assignment mismatch')
        before = callables(reference['abi_snapshot'][name]['abi'])
        require(set(before) == {(x['kind'], x['signature']) for x in item['functions']}, 'Catalogue drift')
        current = callables(art.output['contracts'][path][name]['abi'])
        change = compare(name, before, current, notes.decode())
        if any(change.values()):
            changes[name] = change
        counts.update(kind for kind,_ in current)
        contracts[name] = dict(family=owners[name], source=path, callable_rows=len(current),
                               callable_sha256=sha(encode([current[k] for k in sorted(current)])))
    require(set(contracts) == set(owners) and counts == {'function':948,'constructor':40,'receive':13}
            and [sum(len(x[k]) for x in changes.values()) for k in ('added','removed','parameter_renamed')]
            == [5,25,5], 'Unexpected V12 callable totals')
    files, py = W['python_inventory'](plan, start)
    W['check_deadline'](start)
    return dict(schema=1, build=art.profile, inventory_only=True, dynamic_coverage=False,
                production_approved=False, manifest_sha256=A['MANIFEST_SHA256'], build_files=art.file_pins,
                workload_family_map_sha256=PLAN, v12_notes_sha256=DELTA,
                legacy_catalogue_sha256=plan['function_reference']['sha256'],
                callable_contracts=contracts, changes=changes, callable_kinds=dict(counts),
                concrete_objects=len(graph), internal_objects=len(internal), project_sources=len(sources),
                solidity_implemented=len(definitions), modifiers=len(modifiers), bodyless=bodyless,
                solidity_digest=sha(encode([definitions,modifiers])),
                python_files=len(files), python_definitions=len(py),
                python_digest=sha(encode([files,py])),
                scope='V12 assembled sources and tracked Python. Older mint scenarios excluded. No runtime or service admission.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-capsule', required=True, type=Path)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--check', type=Path)
    target.add_argument('--output', type=Path)
    args = parser.parse_args()
    try:
        result = build(args.source_capsule)
        data = encode(result)
        if args.check:
            require(read(args.check, 1024**2) == data, 'V12 inventory drift')
        else:
            with args.output.open('xb') as f:
                f.write(data)
        print(json.dumps({k:v for k,v in result.items() if type(v) is int}))
        return 0
    except (W['InventoryError'], A['AssemblyError'], deploy.PlanError, ValueError, OSError, KeyError) as error:
        print('V12 inventory refused:', str(error) if isinstance(error, W['InventoryError'])
              else type(error).__name__, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
