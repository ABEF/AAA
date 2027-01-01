"""Recompile PoPL Vault RC1 offline from the recorded pair of main commits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

REVIEW = '3c64f1fe82d414403eb2ccb2222f16c51203aa93b13cccac84ab0f1053e3778c'
HEADS = {'source': 'a60e11685371a25336233d0fde38b11a4b483a54',
         'website': '2a2c672c01c304c2a4302edf031c43863b210584'}
TREE = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'


def reviewed():
    path = Path(__file__).with_name('rc1.py')
    with path.open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or hashlib.sha256(raw).hexdigest() != REVIEW:
        raise ValueError('Unexpected verifier')
    scope = dict(__name__='rc1', __file__=str(path.resolve()))
    exec(compile(raw, str(path), 'exec'), scope)
    return scope


def run(opts):
    r = reviewed()
    c = r['C']
    check, require = c['checked'], c['require']
    require(not any(k.upper() in {
        'GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR',
        'GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_NAMESPACE'}
        for k in os.environ), 'Git redirection')
    repos = {name:c['check_directory'](getattr(opts,name)) for name in HEADS}
    require(repos['source'] != repos['website'], 'Two repositories required')

    def selection(name, pins):
        head, members = r['snapshot'](repos[name], pins, 'head')
        require(head == HEADS[name] and members.keys() == pins.keys(), 'Unexpected main selection')
        return head, members

    # Derive the inventory from the reviewed manifest and catalogue in Git.
    # No previously assembled release or cached compiler output is an input.
    base = json.loads(check(r['ROOT']/c['MANIFEST'], c['PIN']))
    manifest = r['RC']+'popl.json'
    catalog = 'v12/catalog.js'
    meta = {}
    for role, name, pin, dest in (
        ('source', manifest, r['RC_INPUTS'][manifest], c['MANIFEST']),
        ('website', catalog, base['website_sha256']['catalog.js'], 'web/'+catalog)
    ):
        _, members = selection(role, {name:pin})
        [(key, data)] = c['blobs'](repos[role], members)
        require(key == name and c['sha'](data) == pin, 'Metadata mismatch')
        meta[dest] = data
    compiler = json.loads(meta[c['MANIFEST']])['compiler']['compiler_sha256']
    build = opts.output is not None
    if build:
        exe = opts.solc.absolute()
        require(exe.resolve(strict=True) == exe, 'Compiler alias')
        check(exe, compiler, 128 << 20)
        root = opts.output.absolute()
        require(root.resolve() == root and '.git' not in {p.casefold() for p in root.parts}
                and not any(p in root.parents for p in repos.values()), 'Use a separate private folder')
        root.mkdir(mode=0o700, exist_ok=False)
        for dest, data in meta.items():
            c['write'](root/'metadata', dest, data)
    else:
        root = c['check_directory'](opts.verify)
    components = {'metadata':{k:c['sha'](v) for k,v in meta.items()}}
    c['verify_tree'](root/'metadata', components['metadata'])
    files, core, web, deps = r['inventory'](root/'metadata')
    require(c['digest'](files) == TREE, 'Incorrect RC1 member map')
    pins = {'source':core, 'website':web}
    selections = {k:selection(k,v) for k,v in pins.items()}
    for k,v in pins.items():
        check_git = r['compare'](repos[k], v, selections[k], root/k if build else None)
        require(not check_git['missing'] and not check_git['differing'], 'Git input mismatch')
    source, site, out = root/'source', root/'website', root/'assembled'
    components.update(source={**core, **deps}, website=web, assembled=files)
    if build:
        for name, pin in deps.items():
            dep = repos['source']/name
            require(dep.resolve(strict=True) == dep, 'Dependency alias')
            c['write'](source, name, check(dep, pin))
        c['verify_tree'](source, components['source'])
        c['verify_tree'](site, web)
        subprocess.run([sys.executable,'-I','-B',str(source/r['BUILDER']),
                        '--website',str(site),'--output',str(out),'--solc',str(exe)],
                       cwd=source, check=True, timeout=780, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        check(exe, compiler, 128 << 20)

    # A partial directory, even one containing POPL.json, is never a completed run.
    for key, expected in components.items():
        c['verify_tree'](root/key, expected)
    for k,v in pins.items():
        require(selections[k] == selection(k,v), 'Git selection changed')
    receipt = dict(heads=HEADS, tree_sha256=TREE, verifier_sha256=REVIEW,
                   compiler_sha256=compiler, output_sha256=files['guarded-v12/compiler-output.json'],
                   inputs={**{k:len(v) for k,v in pins.items()},'dependencies':len(deps)},
                   assembled_files=len(files), production_approved=False)
    raw = (json.dumps(receipt, sort_keys=True)+'\n').encode()
    if build:
        c['write'](root, 'COMPLETE.json', raw)
    check(root/'COMPLETE.json', c['sha'](raw))
    require({p.name for p in root.iterdir()} == set(components) | {'COMPLETE.json'}, 'Unexpected output')
    return dict(receipt, action='compiled' if build else 'rechecked')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for flag in HEADS:
        parser.add_argument('--'+flag, type=Path, required=True)
    parser.add_argument('--solc', type=Path)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--output', type=Path)
    target.add_argument('--verify', type=Path)
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode or bool(args.solc) != bool(args.output):
        parser.error('Use python -I -B and provide --solc only with --output')
    try:
        print(json.dumps(run(args), sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError,IndexError,subprocess.SubprocessError) as exc:
        parser.exit(1,'RC1 rebuild refused ('+type(exc).__name__+'). Preserve partial outputs.\n')
