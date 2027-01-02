"""Build or verify the isolated RC1 release with both keeper reset guards.

Use --capsule ORIGINAL --guard REVIEWED_KEEPER --output NEW or --verify NEW.
The compiler, website, original RC1 reader and historical evidence are fixed.
Neither package supplies executable code to this tool.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REVIEW = '3c64f1fe82d414403eb2ccb2222f16c51203aa93b13cccac84ab0f1053e3778c'
ORIGINAL = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'
FIRST = 'c05d49c1d54845b4e7510af11842775758092628de44b96446a3ba5a229d5210'
FIRST_TREE = 'edd7e53b772a2565041b8dce506b5390af353b4547cb8ae1acde9dacd5dfc817'
DELTA = '119bf7ac454004d46ee82c5da455c89fe58fba4aeff22eb9d9d4e5c068322e5e'
MONITOR = 'f1d139c313922e679d37e7b4b91462d38274a62b4783ba16cf00b9ddad65458c'
KEEPER = '35f6c7713968126099ba6d1b88ccdeb427b548249137d1b2474073033d609895'
RELEASE = '0d17e3e5f61a680be30169aa823b45aff81d1721a3beb712a2777e467711bd6f'
CHECKER = '1941ebc397c560595ba23e7eee0404312085236c2e4bf9f07736e52aaead093c'
RECEIPT = '85e522a01e706720f1ca1b43af6480b42597887bbfaa18fdccc635da712f02c0'
TREE = '439dbdc24eddd351650c0b093823007803cf4cdf09ccf9bf45ff3d861ecfaebe'
TARGET = 'keeper/monitor.py'
INDEX = 'evidence/v12-keeper-rc1-guard/INDEX.json'
VERIFIER = 'rehearsal/v12-keeper/verify.py'
CONSUMERS = 'scripts/check-guarded-v12-consumers.py'
COMPANION = 'scripts/check-v12-construction.py'
MANIFEST = 'release/popl.json'


def helper(path, pin):
    with path.open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or sha256(raw).hexdigest() != pin:
        raise ValueError('Unreviewed helper')
    ns = dict(__name__='review', __file__=str(path))
    exec(compile(raw, str(path), 'exec'), ns)
    return ns


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def once(raw, before, after):
    if raw.count(before.encode()) != 1:
        raise ValueError('Unexpected integration point')
    return raw.replace(before.encode(), after.encode())


def changes(c, original, files, guard):
    require, checked, sha = c['require'], c['checked'], c['sha']
    first = json.loads(checked(guard/'KEEPER.json', FIRST))
    sources = first['source_files_sha256']
    members = {'service/'+n:h for n,h in sources.items()}
    require(c['verify_tree'](guard, {**members, 'KEEPER.json':FIRST}) == FIRST_TREE,
            'Guard package differs')
    def base(name):
        return checked(original/name, files[name])
    release = json.loads(base(MANIFEST))
    service = release['service_sha256']
    old = release['keeper_sha256']
    require(len(service) == 175 and len(sources) == 38 and first['source_change'] == TARGET
            and first['base_tree_sha256'] == ORIGINAL and first['base_manifest_sha256'] == files[MANIFEST]
            and first['base_keeper_sha256'] == old and first['base_monitor_sha256'] == service[TARGET]
            and sha(canonical({n:service[n] for n in sources})) == old
            and sha(canonical(sources)) == first['keeper_sha256']
            and [n for n in sources if sources[n] != service[n]] == [TARGET], 'Guard scope')
    patch = helper(HERE.parent/'popl-offline/rc_keeper_guard_delta.py', DELTA)
    body = patch['candidate'](checked(guard/'service'/TARGET, sources[TARGET]))
    pins = {**sources, TARGET:sha(body)}
    require(pins[TARGET] == MONITOR != sources[TARGET] and sha(canonical(pins)) == KEEPER,
            'Second guard differs')
    index = dict(schema=1, kind='popl_rc1_guarded_keeper_sources', base_tree_sha256=ORIGINAL,
                 base_manifest_sha256=files[MANIFEST], first_guard_manifest_sha256=FIRST,
                 second_delta_sha256=DELTA, keeper_sources=pins, keeper_sha256=KEEPER,
                 existing_journal_compatible=False, signing_authorized=False,
                 service_adoption_authorized=False, production_approved=False, offline_only=True)
    # Keep the prior verifier mapping and historical index intact. Select the
    # new source set explicitly in the candidate's paired consumer check.
    mapping = 'RELEASES = {'
    addition = f'\n    "{KEEPER}": "v12-keeper-rc1-guard",'
    updates = {TARGET:body, INDEX:canonical(index),
               VERIFIER:once(base(VERIFIER), mapping, mapping+addition),
               CONSUMERS:once(base(CONSUMERS), old, KEEPER)}
    require(INDEX not in files and set(updates)-{INDEX} <= service.keys(), 'Unexpected support set')
    service.update({n:sha(data) for n,data in updates.items()})
    release['keeper_sha256'] = KEEPER
    updates[MANIFEST] = (json.dumps(release, indent=2)+'\n').encode()
    pin = sha(updates[MANIFEST])
    updates[COMPANION] = once(base(COMPANION), files[MANIFEST], pin)
    receipt = json.loads(base('POPL.json'))
    receipt.update(manifest_sha256=pin, construction_checker_sha256=sha(updates[COMPANION]))
    updates['POPL.json'] = canonical(receipt)
    return updates


def build(rc, args):
    c, require = rc['C'], rc['require']
    original, guard = map(c['check_directory'], (args.capsule, args.guard))
    out = args.output.absolute()
    require(out.resolve() == out and not out.exists() and not {guard,original}.intersection(out.parents)
            and '.git' not in {part.casefold() for part in out.parts}, 'Use a new private sibling')
    files, _, _, _ = rc['inventory'](original)
    require(c['verify_tree'](original, files) == ORIGINAL, 'Original RC1 required')
    updates = changes(c, original, files, guard)
    expected = {**files, **{n:c['sha'](data) for n,data in updates.items()}}
    require(c['digest'](expected) == TREE and expected[MANIFEST] == RELEASE, 'Unreviewed output')
    out.mkdir(mode=0o700, exist_ok=False)
    for name,pin in expected.items():
        limit = 32 << 20 if name == 'guarded-v12/compiler-output.json' else c['MAX_FILE']
        data = updates[name] if name in updates else c['checked'](original/name, pin, limit)
        c['write'](out, name, data)
    return out


def verify(rc, folder):
    # Independent of the input trees and patch code. Reconstruct the exact
    # file inventory using the separately pinned manifest and catalogue.
    c, require = rc['C'], rc['require']
    root = c['check_directory'](folder)
    def read(name, pin):
        require((root/name).resolve(strict=True) == root/name, 'Indirect member')
        return c['checked'](root/name,pin)
    m = json.loads(read(MANIFEST, RELEASE))
    comp, service = m['compiler'], m['service_sha256']
    index = json.loads(read(INDEX, service[INDEX]))
    keeper = index['keeper_sources']
    require(m['production_approved'] is comp['production_approved'] is False
            and len(service) == 176 and len(keeper) == 38 and keeper[TARGET] == MONITOR
            and keeper == {n:service[n] for n in keeper}
            and c['sha'](canonical(keeper)) == index['keeper_sha256'] == m['keeper_sha256'] == KEEPER,
            'Release scope')
    web = {'web/v12/'+n:h for n,h in m['website_sha256'].items()}
    catalogue = read('web/v12/catalog.js', web['web/v12/catalog.js'])
    images = json.loads(catalogue.split(b'export const catalog = ',1)[1].strip()[:-1])['images']
    web.update({'web/assets/nfts/'+n:h for n,h in images.items()})
    # Only the companion and assembly receipt change among the generated files.
    expected = {**comp['compiler_content_sha256'], **comp['controls_sha256'], **web,
                **service, MANIFEST:RELEASE, **rc['GENERATED'], COMPANION:CHECKER, 'POPL.json':RECEIPT}
    require(len(expected) == 2466 and len(web) == 2179 and c['digest'](expected) == TREE
            and c['verify_tree'](root, expected) == TREE, 'Guarded tree differs')
    receipt = json.loads(read('POPL.json', expected['POPL.json']))
    require(receipt['manifest_sha256'] == RELEASE and receipt['construction_checker_sha256'] == expected[COMPANION]
            and receipt['offline_only'] is True and receipt['production_approved'] is False
            and receipt['build'] == comp['profile'], 'Receipt mismatch')
    return dict(files=len(expected), service_files=len(service), website_files=len(web),
                keeper_files=len(keeper), tree_sha256=TREE, manifest_sha256=RELEASE,
                keeper_sha256=KEEPER, monitor_sha256=MONITOR, service_map_sha256=c['digest'](service),
                receipt_sha256=expected['POPL.json'], construction_checker_sha256=expected[COMPANION],
                keeper_index_sha256=service[INDEX], original_tree_sha256=ORIGINAL,
                first_guard_manifest_sha256=FIRST, second_delta_sha256=DELTA,
                offline_only=True, production_approved=False, existing_journal_compatible=False,
                signing_authorized=False, service_adoption_authorized=False, corrected_reader_included=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--capsule', type=Path)
    parser.add_argument('--guard', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', type=Path)
    mode.add_argument('--verify', type=Path)
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        parser.error('Use python -I -B')
    if not (bool(args.output) == bool(args.capsule) == bool(args.guard)):
        parser.error('Use --capsule and --guard only with --output')
    try:
        rc = helper(HERE/'rc1.py', REVIEW)
        result = verify(rc, build(rc,args) if args.output else args.verify)
    except (OSError,ValueError,TypeError,KeyError,IndexError,SyntaxError):
        parser.exit(1,'Guarded release refused. Preserve inputs and partial output.\n')
    print(json.dumps(dict(result, mode='built' if args.output else 'verified'),sort_keys=True))
