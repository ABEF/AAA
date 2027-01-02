"""Join the reviewed RC1 keeper, dual-source catalogue and rollup payout reader.

Only offline, byte-pinned review inputs are accepted. Verification requires
neither source package nor a working installation. No adoption or signing.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
BUILDER = 'a98f3201d3d3dea6125d041901b4a658ed03085520552c375c4c9cc3464d5596'
READER = 'dbdfb7d1d3d9cd9fe95848ebec58c89937a9fb97513a3d19ae7807a96ba1fd97'
PRINCIPAL = '2d12f292b02f870010370c3e9858b8eef57436b87fbde2d035f0d64481718dea'
RELEASE = '742999543bce70d7741dc4c6048afe44b55dbce89b5c0292718e0d6ff8a89f91'
CHECKER = '53d1312d5022e8c7d6d3cff0cf0504a7da2996bf8b8f27ce476ccae6ea232466'
RECEIPT = '9c1804687cdd05bc4bb9d17c78b92abb90abe507dd41bd010fe1da17c8b28893'
TREE = '6b5d79a6b7b6b527ee83b713624d579e04e406983cafa9bb0e467a9dfcf9359b'
SERVICE = '14bca9a8f3dc7ea7c7a5b555461b463cf162d0df3bd6d38e7d79509b08a518c4'
CATALOGUE = 'frontend_api/runtime_catalogue.py'
PAYOUT = frozenset(('frontend_api/read_batch/WalletPrincipalBatch.sol',
                    'frontend_api/read_batch/WalletPrincipalBatch.json',
                    'scripts/reconcile-principal.py', 'zzz_ops/principal_page.py'))
PROFILE = 'static_page_arbsys_1'


def tools():
    path = HERE/'rc1_guarded_release.py'
    with path.open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or sha256(raw).hexdigest() != BUILDER:
        raise ValueError('Unverified release verifier')
    guard = dict(__file__=str(path), __name__='verified_guard')
    exec(compile(raw, str(path), 'exec'), guard)
    rc = guard['helper'](HERE/'rc1.py', guard['REVIEW'])
    return rc, guard


def package(c, root, name, pin):
    manifest = json.loads(c['checked'](root/name, pin))
    sources = manifest['service_sha256']
    c['require'](len(sources) == 175 and c['digest'](sources) == manifest['service_map_sha256']
                 and manifest['production_approved'] is False, 'Package scope')
    c['verify_tree'](root, {name:pin, **{'service/'+k:v for k,v in sources.items()}})
    return manifest


def inventory(rc, guard, root, manifest):
    # The reviewed compiler, controls and website do not change. Only read
    # paths from digest-checked data. Never load a Python module from root.
    c = rc['C']
    web = {'web/v12/'+k:v for k,v in manifest['website_sha256'].items()}
    name = 'web/v12/catalog.js'
    c['require']((root/name).resolve(strict=True) == root/name, 'Indirect catalogue')
    catalog = c['checked'](root/name, web[name])
    images = json.loads(catalog.split(b'export const catalog = ',1)[1].strip()[:-1])['images']
    web.update({'web/assets/nfts/'+k:v for k,v in images.items()})
    compiler = manifest['compiler']
    files = {**compiler['compiler_content_sha256'], **compiler['controls_sha256'], **web,
             **manifest['service_sha256'], guard['MANIFEST']:RELEASE, **rc['GENERATED'],
             guard['COMPANION']:CHECKER, 'POPL.json':RECEIPT}
    c['require'](len(files) == 2466 and len(web) == 2179 and c['digest'](files) == TREE,
                 'Unexpected inventory')
    return files


def assemble(rc, guard, args):
    c, check = rc['C'], rc['require']
    original, reader, operator = map(c['check_directory'], (args.guarded, args.reader, args.principal))
    out = args.output.absolute()
    check(out.resolve() == out and out.parent.is_dir() and not out.exists() and not out.is_symlink()
          and not {reader, operator, original}.intersection(out.parents)
          and '.git' not in {p.casefold() for p in out.parts}, 'Use a fresh private sibling')
    guard['verify'](rc, original)
    dual = package(c, reader, 'READER.json', READER)
    payout = package(c, operator, 'PRINCIPAL.json', PRINCIPAL)
    name, companion = guard['MANIFEST'], guard['COMPANION']
    manifest = json.loads(c['checked'](original/name, guard['RELEASE']))
    service = manifest['service_sha256']
    before, after = dual['service_sha256'], payout['service_sha256']
    # Preserve the new keeper and companions. Importing the complete
    # standalone reader would silently restore its older keeper sources.
    check(dual['source_change'] == CATALOGUE and dual['base_tree_sha256'] == guard['ORIGINAL']
          and dual['fresh_catalogue_required'] is dual['fresh_checkpoint_required'] is True
          and payout['base_reader_sha256'] == READER and payout['principal_read_profile'] == PROFILE
          and payout['operator_only'] is True and payout['ready_for_submission'] is False
          and set(payout['changed']) == PAYOUT and after.keys() == before.keys()
          and {k for k in before if before[k] != after[k]} == PAYOUT
          and set(service) == set(before) | {guard['INDEX']}
          and {k for k in before if before[k] != service[k]} ==
              {CATALOGUE, guard['TARGET'], guard['CONSUMERS'], guard['VERIFIER']}, 'Overlay scope')
    updates = {CATALOGUE:c['checked'](reader/'service'/CATALOGUE, before[CATALOGUE])}
    for path in PAYOUT:
        updates[path] = c['checked'](operator/'service'/path, after[path])
    service.update({k:c['sha'](v) for k,v in updates.items()})
    updates[name] = (json.dumps(manifest, indent=2)+'\n').encode()
    updates[companion] = guard['once'](c['checked'](original/companion, guard['CHECKER']),
                                      guard['RELEASE'], RELEASE)
    receipt = json.loads(c['checked'](original/'POPL.json', guard['RECEIPT']))
    receipt.update(manifest_sha256=RELEASE, construction_checker_sha256=CHECKER)
    updates['POPL.json'] = guard['canonical'](receipt)
    files = inventory(rc, guard, original, manifest)
    check(all(c['sha'](v) == files[k] for k,v in updates.items()), 'Unexpected changes')
    out.mkdir(mode=0o700, exist_ok=False)
    for path,pin in files.items():
        limit = 32 << 20 if path == 'guarded-v12/compiler-output.json' else c['MAX_FILE']
        data = updates[path] if path in updates else c['checked'](original/path, pin, limit)
        c['write'](out, path, data)
    return out


def verify(folder):
    rc, guard = tools()
    c, check = rc['C'], rc['require']
    root = c['check_directory'](folder)
    path = root/guard['MANIFEST']
    check(path.resolve(strict=True) == path, 'Indirect manifest')
    m = json.loads(c['checked'](path, RELEASE))
    files = inventory(rc, guard, root, m)
    check(c['verify_tree'](root, files) == TREE, 'Release differs')
    service = m['service_sha256']
    index = json.loads(c['checked'](root/guard['INDEX'], service[guard['INDEX']]))
    keeper = index['keeper_sources']
    receipt = json.loads(c['checked'](root/'POPL.json', RECEIPT))
    check(len(service) == 176 and c['digest'](service) == SERVICE
          and len(keeper) == 38 and keeper == {k:service[k] for k in keeper}
          and c['sha'](guard['canonical'](keeper)) == index['keeper_sha256'] ==
              guard['KEEPER'] == m['keeper_sha256']
          and receipt['manifest_sha256'] == RELEASE and receipt['construction_checker_sha256'] == CHECKER
          and m['production_approved'] is m['compiler']['production_approved'] is
              receipt['production_approved'] is False and receipt['offline_only'] is True, 'Bindings')
    return dict(files=len(files), service_files=len(service), website_files=2179, keeper_files=len(keeper),
                manifest_sha256=RELEASE, tree_sha256=TREE, keeper_sha256=guard['KEEPER'],
                service_map_sha256=SERVICE, construction_checker_sha256=CHECKER, receipt_sha256=RECEIPT,
                corrected_reader_included=True, principal_read_profile=PROFILE, offline_only=True,
                fresh_catalogue_required=True, fresh_checkpoint_required=True, existing_journal_compatible=False,
                production_approved=False, signing_authorized=False, service_adoption_authorized=False)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('guarded', 'reader', 'principal'):
        cli.add_argument('--'+name, type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', type=Path)
    mode.add_argument('--verify', type=Path)
    args = cli.parse_args()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        cli.error('Use python -I -B')
    if not (bool(args.output) == bool(args.guarded) == bool(args.reader) == bool(args.principal)):
        cli.error('Use --guarded, --reader and --principal together only with --output')
    try:
        folder = assemble(*tools(), args) if args.output else args.verify
        result = verify(folder)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        cli.exit(1, 'Unified RC1 review refused. Preserve inputs and partial output.\n')
    print(json.dumps(dict(result, mode='built' if args.output else 'verified'),sort_keys=True))
