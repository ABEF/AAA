"""Reproduce the isolated dual-price reader from an intact Vault RC1 assembly.

Runs no code from the input or output. The new reader identity requires a fresh
catalogue and checkpoint. This is a review tool, never a service installer.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
REVIEW = '3c64f1fe82d414403eb2ccb2222f16c51203aa93b13cccac84ab0f1053e3778c'
PATCH = '6421e78a019d7d7ae49e5ce1180eeb83018ddda451b5f55c72a50c3d01f38612'
REFERENCE = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'
SERVICE = '242fa2e983411a068e6f99233ffc656b209c239ab82abcf8b24c499292081768'


def reviewed(path, pin):
    with path.open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError('Unreviewed helper')
    ns = dict(__name__='review', __file__=str(path))
    exec(compile(raw, str(path), 'exec'), ns)
    return ns


def run(args):
    rc = reviewed(HERE/'rc1.py', REVIEW)
    fix = reviewed(HERE.parent/'popl-offline/rc_wallet_ledger_patch.py', PATCH)
    c, require = rc['C'], rc['require']
    manifest_path = rc['RC'] + 'popl.json'
    manifest_pin = rc['RC_INPUTS'][manifest_path]
    manifest = json.loads(c['checked'](rc['ROOT']/manifest_path, manifest_pin))
    base = manifest['service_sha256']
    target = fix['TARGET']
    expected = dict(base)
    expected[target] = fix['FIXED']
    require(manifest['production_approved'] is False and len(expected) == 175
            and base[target] == fix['BASE'] and c['digest'](expected) == SERVICE,
            'Unexpected service identity')
    receipt = dict(schema=1, kind='popl_dual_price_reader_review', base_tree_sha256=REFERENCE,
                   base_manifest_sha256=manifest_pin, source_change=target, patch_sha256=PATCH,
                   service_map_sha256=SERVICE, service_sha256=expected, production_approved=False,
                   offline_only=True, fresh_catalogue_required=True, fresh_checkpoint_required=True)
    raw = (json.dumps(receipt, sort_keys=True, indent=2)+'\n').encode()
    if args.output:
        original = c['check_directory'](args.capsule)
        dest = args.output.absolute()
        require(dest.resolve() == dest and original not in dest.parents
                and '.git' not in {p.casefold() for p in dest.parts}, 'Use a new private sibling')
        files, _, _, _ = rc['inventory'](original)
        require(c['verify_tree'](original, files) == REFERENCE, 'Incorrect source assembly')
        dest.mkdir(mode=0o700, exist_ok=False)
        for name, pin in base.items():
            content = c['checked'](original/name, pin)
            if name == target:
                content = fix['amended'](content)
            c['write'](dest/'service', name, content)
        c['verify_tree'](dest/'service', expected)
        c['write'](dest, 'READER.json', raw)
    else:
        dest = c['check_directory'](args.verify)
    members = {'service/'+k: v for k, v in expected.items()}
    members['READER.json'] = c['sha'](raw)
    c['verify_tree'](dest, members)
    return dict(mode='built' if args.output else 'verified', service_files=len(expected),
                service_map_sha256=SERVICE, reader_manifest_sha256=members['READER.json'],
                production_approved=False, offline_only=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('--capsule', type=Path)
    target = cli.add_mutually_exclusive_group(required=True)
    target.add_argument('--output', type=Path)
    target.add_argument('--verify', type=Path)
    args = cli.parse_args()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        cli.error('Use python -I -B')
    if bool(args.output) != bool(args.capsule):
        cli.error('Supply --capsule only with --output')
    try:
        result = run(args)
    except (OSError, ValueError, KeyError, TypeError):
        cli.exit(1, 'Reader review refused. Preserve inputs and partial output.\n')
    print(json.dumps(result, sort_keys=True))
