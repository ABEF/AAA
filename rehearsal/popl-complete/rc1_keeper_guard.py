"""Build or verify the 38-source unsigned keeper reset-read candidate.

Use --capsule with --output for a new private sibling of an intact RC1
assembly. Verify with --verify alone. Only the pinned local review helpers
are executed. This tool neither accepts a journal nor starts a keeper.
"""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REVIEW = '3c64f1fe82d414403eb2ccb2222f16c51203aa93b13cccac84ab0f1053e3778c'
PATCH = 'c2ff773665cd14a832a1c8b72b16c223f99ff19ee5d514a95c8a2e632d8cbb8d'
REFERENCE = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'
BEFORE = '56a71ced9f97ad821db0c7d67f72ccc42aeb05ee8950c0c141d964fd0eaefc71'
AFTER = 'b2dc47ad0e087fcf2b1f1fd4cddcc8608135264681cf091f2510cd9ba9c5c0e8'
MONITOR = '96dce384e1f9b5e52e5c10e5bfa6af97fa8f6e1bce18fd38341d1e058ae7a8ac'
PROFILE = 'keeper/v12_profile.py'


def helper(path, pin):
    with path.open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or sha256(raw).hexdigest() != pin:
        raise ValueError('Unreviewed helper')
    ns = dict(__name__='review', __file__=str(path))
    exec(compile(raw, str(path), 'exec'), ns)
    return ns


def keeper_digest(pins):
    # The V12 source map uses compact JSON, unlike the assembly inventory.
    return sha256(json.dumps(pins, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def run(args):
    rc = helper(HERE/'rc1.py', REVIEW)
    patch = helper(HERE.parent/'popl-offline/rc_keeper_time_guard.py', PATCH)
    c, require = rc['C'], rc['require']
    manifest_path = rc['RC']+'popl.json'
    pin = rc['RC_INPUTS'][manifest_path]
    manifest = json.loads(c['checked'](rc['ROOT']/manifest_path, pin))
    service = manifest['service_sha256']
    profile = c['checked'](rc['ROOT']/PROFILE, service[PROFILE])
    groups = [ast.literal_eval(node.value) for node in ast.parse(profile).body
              if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'SOURCE_FILES']
    require(len(groups) == 1 and len(groups[0]) == 38, 'Keeper membership')
    base = {name:service[name] for name in groups[0]}
    require(manifest['production_approved'] is False and len(base) == 38 and
            keeper_digest(base) == manifest['keeper_sha256'] == BEFORE, 'Unexpected base')
    target = patch['MONITOR']
    expected = dict(base)
    expected[target] = MONITOR
    require(keeper_digest(expected) == AFTER and base[target] != MONITOR, 'Unexpected candidate')
    receipt = dict(schema=1, kind='popl_keeper_reset_read_review', base_tree_sha256=REFERENCE,
                   base_manifest_sha256=pin, base_keeper_sha256=BEFORE, base_monitor_sha256=base[target],
                   source_change=target, patch_sha256=PATCH, keeper_sha256=AFTER,
                   source_files_sha256=expected, offline_only=True, production_approved=False,
                   signing_authorized=False, service_adoption_authorized=False,
                   existing_journal_compatible=False)
    raw = (json.dumps(receipt, sort_keys=True, indent=2)+'\n').encode()
    if args.output:
        original = c['check_directory'](args.capsule)
        dest = args.output.absolute()
        require(dest.resolve() == dest and not dest.exists() and original not in dest.parents
                and '.git' not in {part.casefold() for part in dest.parts}, 'Use a new private sibling')
        files, _, _, _ = rc['inventory'](original)
        require(c['verify_tree'](original, files) == REFERENCE, 'Incorrect source assembly')
        changed = patch['candidate'](c['checked'](original/target, base[target]))
        require(c['sha'](changed) == MONITOR, 'Reset guard differs from the reviewed candidate')
        dest.mkdir(mode=0o700, exist_ok=False)
        for name, old_pin in base.items():
            content = changed if name == target else c['checked'](original/name, old_pin)
            c['write'](dest/'service', name, content)
        c['verify_tree'](dest/'service', expected)
        c['write'](dest, 'KEEPER.json', raw)
    else:
        dest = c['check_directory'](args.verify)
    members = {'service/'+name:value for name,value in expected.items()}
    members['KEEPER.json'] = c['sha'](raw)
    tree = c['verify_tree'](dest, members)
    return dict(mode='built' if args.output else 'verified', source_count=len(expected),
                keeper_sha256=AFTER, manifest_sha256=members['KEEPER.json'], tree_sha256=tree,
                offline_only=True, production_approved=False, existing_journal_compatible=False)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('--capsule', type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', type=Path)
    mode.add_argument('--verify', type=Path)
    args = cli.parse_args()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        cli.error('Use python -I -B')
    if bool(args.output) != bool(args.capsule):
        cli.error('Supply --capsule only with --output')
    try:
        result = run(args)
    except (OSError, ValueError, KeyError, TypeError, IndexError, SyntaxError):
        cli.exit(1, 'Keeper review refused. Preserve inputs and partial output.\n')
    print(json.dumps(result, sort_keys=True))
