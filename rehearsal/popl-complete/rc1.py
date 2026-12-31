"""Reproduce Vault RC1 from a pair of immutable Git selections. No release adoption."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HELPER = '3cf57a12860d1c9293d2472f6fc2673c5980e960fe34fc06f9114b03b716691d'
BUILDER = 'scripts/popl-vault-candidate.py'
RC = 'release/vault-rc1/'
RC_INPUTS = {
    BUILDER: '715e9e5fdd66bc923b040b6095cd90849b68242e540f08c34eb6ef8dc82ab16f',
    'rehearsal/popl-offline/compile_release.py': '414710f8d1a04b0194ced4975cf72db7cb2851438cc0344fa293796a497ea63c',
    'scripts/check-v12-construction.py': '862701ef9abb3f4d7b9f26069b3729ddf8496af8d265b93260b824b6d1f53ab4',
    RC+'graph.json': 'fa97b66d160def77bdb517530c30cdf550988f538ab2752956162b4fab0d0286',
    RC+'ZZZVault.sol': 'f0efe7c0a062fa36525d88627db0ad0e11caeb1bc036f6fd46ebb0d2ada617aa',
    RC+'popl.json': '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670',
}
GENERATED = {
    'scripts/check-v12-construction.py': '0dd82ebec0efd6da90ec4edb1fe94cc0a70dd9146d4418da13ea264d30fc021e',
    'guarded-v12/BUILD.json': 'fa186738369c55696ca2e16d9354090d8b2f72385caa216d9a075c9a9d01fbe5',
    'guarded-v12/compiler-input.json': 'c798902360079e80ffcaaacf7d415d414b94ca5c283948c7c76afb0fe7b56e40',
    'guarded-v12/compiler-output.json': 'fb8fbf3dcda36a9c057af97434da72fd77d87bb31f7f6896b01b570fa4158e84',
    'POPL.json': '661a2f9719b24cbf38dd90a0cc526f786aef62426f8345129728d0798fa0afa5',
}


def common():
    # Execute only the reviewed helper bytes. The reference capsule is data.
    p = Path(__file__).with_name('clean.py')
    with p.open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or hashlib.sha256(raw).hexdigest() != HELPER:
        raise ValueError('Unreviewed helper')
    ns = dict(__name__='clean', __file__=str(p.resolve()))
    exec(compile(raw, str(p), 'exec'), ns)
    return ns


C = common()
require, checked, git = C['require'], C['checked'], C['git']


def inventory(reference):
    # The RC assembler verifies the original release before adapting it.
    # The pinned published manifest is the reviewer's specification. Every
    # required input, including that manifest, is checked in each selection.
    manifest = C['MANIFEST']
    base = json.loads(checked(ROOT/manifest, C['PIN']))
    fresh = json.loads(checked(reference/manifest, RC_INPUTS[RC+'popl.json']))
    require(fresh['production_approved'] is False and fresh['compiler']['production_approved'] is False
            and fresh['website_sha256'] == base['website_sha256'], 'Reference identity')
    content = base['compiler']['compiler_content_sha256']
    deps = {n:h for n,h in content.items() if n.startswith('node_modules/')}
    source = {base['sources'].get(n,n):h for n,h in content.items() if n not in deps}
    source.update(base['compiler']['controls_sha256'])
    source.update(base['service_sha256'])
    source.update({manifest:C['PIN'], C['BUILD']:C['ASSEMBLER'], **RC_INPUTS})
    web = {'v12/'+n:h for n,h in base['website_sha256'].items()}
    catalogue = checked(reference/'web/v12/catalog.js', web['v12/catalog.js'])
    images = json.loads(catalogue.split(b'export const catalog = ',1)[1].strip()[:-1])['images']
    web.update({'assets/nfts/'+n:h for n,h in images.items()})
    files = {**fresh['compiler']['compiler_content_sha256'], **fresh['compiler']['controls_sha256'],
             **fresh['service_sha256'], manifest:RC_INPUTS[RC+'popl.json'], **GENERATED,
             **{'web/'+n:h for n,h in web.items()}}
    require((len(source), len(web), len(deps), len(files)) == (249,2179,39,2465), 'Unexpected RC1 scope')
    for paths in (files,source,web,deps):
        require(len(set(n.casefold() for n in paths)) == len(paths), 'Aliased member')
        for n in paths:
            require(re.fullmatch(r'[A-Za-z0-9_@./-]+',n)
                    and all(p not in ('', '.', '..') for p in n.split('/')), 'Unsafe member')
    return files, source, web, deps


def snapshot(repo, pins, mode):
    require(git(repo,'rev-parse','--show-prefix').strip()==b'', 'Use repository roots')
    require(git(repo,'symbolic-ref','--short','HEAD').strip()==b'main', 'Expected main')
    if mode=='index':
        return None, C['selected_index'](repo,pins)
    require(mode=='head', 'Unexpected source mode')
    commit = git(repo,'rev-parse','--verify','HEAD^{commit}').strip().decode('ascii')
    require(re.fullmatch('[a-f0-9]{40}|[a-f0-9]{64}',commit), 'Invalid commit')
    members = {}
    for entry in git(repo,'ls-tree','-r','-z',commit).split(b'\0'):
        if not entry:
            continue
        meta, path = entry.split(b'\t',1)
        name = os.fsdecode(path)
        if name not in pins:
            continue
        mode_bits,kind,oid = meta.split()
        require(mode_bits in (b'100644',b'100755') and kind==b'blob' and name not in members
                and re.fullmatch(rb'[a-f0-9]{40}|[a-f0-9]{64}',oid), 'Invalid tree entry')
        members[name] = oid.decode('ascii')
    return commit,members


def compare(repo, pins, selection, destination=None):
    commit, members = selection
    result = dict(expected=len(pins), commit=commit, object_map_sha256=C['digest'](members),
                  missing=sorted(pins.keys()-members.keys()), differing=[])
    for name,data in C['blobs'](repo,members):
        if C['sha'](data)!=pins[name]:
            result['differing'].append(name)
        elif destination is not None:
            C['write'](destination,name,data)
    return result


def build(root, reference, files, core, web, deps):
    source, site, out = root/'source',root/'website',root/'assembled'
    for name,h in deps.items():
        p = ROOT/name
        require(p.resolve(strict=True)==p, 'Dependency alias')
        C['write'](source,name,checked(p,h))
    C['verify_tree'](source,{**core,**deps})
    C['verify_tree'](site,web)
    # No imports from the candidate reference or uncontrolled working files.
    command = [sys.executable,'-I','-B',str(source/BUILDER),'--website',str(site),
               '--compiler-output',str(reference/'guarded-v12/compiler-output.json'),'--output',str(out)]
    subprocess.run(command,cwd=source,check=True,timeout=480,stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    C['verify_tree'](source,{**core,**deps})
    C['verify_tree'](site,web)
    return C['verify_tree'](out,files)


def verify(opts):
    reference = C['check_directory'](opts.reference)
    files,core,web,deps = inventory(reference)
    digest = C['verify_tree'](reference,files)
    report = dict(scope=opts.mode,manifest_sha256=RC_INPUTS[RC+'popl.json'],reference_sha256=digest,
                  files=len(files),dependency_count=len(deps),rebuilt=False,production_approved=False)
    if opts.mode=='inspect':
        return report
    require(not any(k in os.environ for k in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR',
            'GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES')), 'Unexpected Git context')
    source, site = C['check_directory'](opts.source), C['check_directory'](opts.website)
    require(source!=site, 'Two repositories required')
    repos = {'source':(source,core),'website':(site,web)}
    selections = {k:snapshot(repo,pins,opts.mode) for k,(repo,pins) in repos.items()}
    out = None
    if opts.output is not None:
        out = opts.output.absolute()
        require(out.resolve()==out and reference not in out.parents and '.git' not in
                {s.casefold() for s in out.parts}, 'Unsafe destination')
        out.mkdir(exist_ok=False)
    for k,(repo,pins) in repos.items():
        report[k] = compare(repo,pins,selections[k],out/k if out else None)
    report['matches'] = all(not report[k]['missing'] and not report[k]['differing'] for k in repos)
    if out and report['matches']:
        require(build(out,reference,files,core,web,deps)==digest,'Reproduction mismatch')
        report['rebuilt'] = True
    for k,(repo,pins) in repos.items():
        require(selections[k]==snapshot(repo,pins,opts.mode),'Selection changed')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('mode',choices=('inspect','index','head'))
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--source',type=Path,default=ROOT)
    parser.add_argument('--website',type=Path)
    parser.add_argument('--output',type=Path)
    opts = parser.parse_args()
    if not (sys.flags.isolated and sys.flags.dont_write_bytecode):
        parser.error('Use python -I -B')
    if (opts.mode=='inspect') != (opts.website is None) or (opts.mode=='inspect' and opts.output):
        parser.error('Use inspect with reference only, or index/head with both repositories.')
    try:
        report = verify(opts)
    except (OSError,ValueError,TypeError,KeyError,IndexError,subprocess.SubprocessError):
        parser.exit(1,'RC1 verification refused. Preserve inputs and partial output.\n')
    print(json.dumps(report,sort_keys=True))
    return 0 if report.get('matches',True) else 2


if __name__=='__main__':
    sys.exit(main())
