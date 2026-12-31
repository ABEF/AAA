"""Verify the offline PoPL tree or reproduce it from reviewed Git blobs or working files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'release/popl.json'
BUILD = 'scripts/popl-release.py'
PIN = '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
# The assembler is executed but is not itself a member of its output.
ASSEMBLER = 'a7940021e0c4e1182996f20bfef24b33b9737572d62984ce7342f65e8ad8a0f5'
GENERATED = {
    'guarded-v12/BUILD.json': '864efd5131b15feaf1373f8f2e3963a398f35b046e8ddb529bb5edb3bd8c2856',
    'guarded-v12/compiler-input.json': '89951eb7eda45bda9f93a348f93157e31b278873761bd35974f3e923b1dc0141',
    'guarded-v12/compiler-output.json': '5002836376d7d36fdc650ad409fff5baf3095d9e7085d784c1edd6deceda15f5',
    'POPL.json': '34d33530618590f40ebd3d3aa45e36dd62f33ea7bb24d54a624520ded4275fae',
}
MAX_FILE = 2 << 20
BATCH = 8 << 20


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(values):
    return sha(json.dumps(values, sort_keys=True).encode())


def regular(path, directory=False):
    st = path.lstat()
    require(not getattr(st, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and (stat.S_ISDIR if directory else stat.S_ISREG)(st.st_mode), 'Unexpected file type')
    return st.st_size


def check_directory(path):
    resolved = path.resolve(strict=True)
    require(Path(os.path.abspath(path)) == resolved, 'Directory alias')
    regular(path, True)
    return resolved


def checked(path, expected, limit=MAX_FILE):
    size = regular(path)
    require(size <= limit, 'Member too large')
    with path.open('rb') as stream:
        raw = stream.read(limit+1)
    require(len(raw) == size and sha(raw) == expected, 'Member mismatch')
    return raw


def plan(root):
    """Use only the separately pinned manifest and catalogue to select filenames."""
    m = json.loads(checked(root/MANIFEST, PIN))
    compiler = m['compiler']
    content = compiler['compiler_content_sha256']
    deps = {n:h for n,h in content.items() if n.startswith('node_modules/')}
    core = {m['sources'].get(n,n):h for n,h in content.items() if n not in deps}
    shared = {**compiler['controls_sha256'], **m['service_sha256'], MANIFEST:PIN}
    core.update(shared)
    core[BUILD] = ASSEMBLER
    web = {'v12/'+n:h for n,h in m['website_sha256'].items()}
    catalogue = checked(root/'web/v12/catalog.js', web['v12/catalog.js'])
    images = json.loads(catalogue.split(b'export const catalog = ',1)[1].strip()[:-1])['images']
    web.update({'assets/nfts/'+n:h for n,h in images.items()})
    files = {**content, **shared, **GENERATED, **{'web/'+n:h for n,h in web.items()}}
    require((len(content), len(deps), len(m['service_sha256']), len(images),
             len(core), len(web), len(files)) == (101,39,175,2168,243,2179,2464), 'Release scope')
    for paths in (files, core, web):
        require(len(set(n.casefold() for n in paths)) == len(paths), 'Aliased member')
        for n in paths:
            require(re.fullmatch(r'[A-Za-z0-9_@./-]+',n) and
                    all(p not in ('', '.', '..') for p in n.split('/')), 'Unsafe member')
    return files, core, web, deps


def verify_tree(root, files):
    """Exact member set including empty directories. Never import code from this tree."""
    dirs = {p.as_posix() for n in files for p in Path(n).parents}
    seen = set()
    def visit(path):
        regular(path, True)
        with os.scandir(path) as entries:
            for entry in entries:
                child = path/entry.name
                name = child.relative_to(root).as_posix()
                if name in dirs:
                    visit(child)
                else:
                    require(name in files and name not in seen, 'Unexpected member')
                    limit = 32 << 20 if name == 'guarded-v12/compiler-output.json' else MAX_FILE
                    checked(child, files[name], limit)
                    seen.add(name)
    visit(root)
    require(seen == files.keys(), 'Missing member')
    return digest(files)


def git(repo, *args, payload=b''):
    # No lazy fetch, checkout hooks, missing-object downloads or replacement objects.
    result = subprocess.run(['git','--no-replace-objects','-C',str(repo),*args], input=payload,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90,
                            env=dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0',
                                     GIT_OPTIONAL_LOCKS='0'), check=True)
    return result.stdout


def selected_index(repo, pins):
    index = {}
    for row in git(repo,'ls-files','--stage','-z').split(b'\0'):
        if not row:
            continue
        info, path = row.split(b'\t',1)
        name = os.fsdecode(path)
        if name not in pins:
            continue
        mode, oid, stage = info.split()
        require(mode in (b'100644', b'100755') and stage == b'0' and name not in index
                and re.fullmatch(rb'[a-f0-9]{40}|[a-f0-9]{64}', oid), 'Invalid Git entry')
        index[name] = oid.decode('ascii')
    return index


def blobs(repo, index):
    # Size-check before reading, then verify every returned object and frame.
    if not index:
        return
    names = sorted(index)
    payload = ''.join(index[n]+'\n' for n in names).encode()
    sizes = git(repo, 'cat-file', '--batch-check', payload=payload).splitlines()
    require(len(sizes) == len(names), 'Missing Git metadata')
    chunk = []
    size = 0
    for name, header in zip(names, sizes, strict=True):
        oid, kind, length = header.split()
        length = int(length)
        require(oid == index[name].encode() and kind == b'blob' and
                0 <= length <= MAX_FILE, 'Unexpected Git member')
        chunk.append((name,header,length))
        size += length
        if size >= BATCH or len(chunk) >= 128 or name == names[-1]:
            request = ''.join(index[n]+'\n' for n,_,_ in chunk).encode()
            data = git(repo,'cat-file','--batch',payload=request)
            at = 0
            for key, expected, count in chunk:
                require(data.startswith(expected+b'\n',at), 'Git blob identity')
                at += len(expected)+1
                yield key, data[at:at+count]
                at += count
                require(data[at:at+1] == b'\n', 'Git blob length')
                at += 1
            require(at == len(data), 'Trailing Git bytes')
            chunk, size = [], 0


def write(root, name, data):
    path = root/name
    path.parent.mkdir(parents=True, exist_ok=True)
    require(path.resolve() == path, 'Output alias')
    with path.open('xb') as f:
        f.write(data)


def inputs(repo, pins, dest=None, *, working=False):
    if working:
        def rows():
            for n,h in sorted(pins.items()):
                path = repo/n
                require(path.resolve(strict=True) == path, 'Input alias')
                yield n, checked(path,h)
        source = rows()
        result = dict(count=len(pins), worktree_digest=digest(pins))
    else:
        index = selected_index(repo,pins)
        source = blobs(repo,index)
        result = dict(count=len(index), index_digest=digest(index), missing=sorted(pins.keys()-index.keys()),
                      differing=[])
    if dest is not None:
        dest.mkdir()
    for name, data in source:
        if sha(data) != pins[name]:
            result['differing'].append(name)
        elif dest is not None:
            write(dest,name,data)
    if not working:
        require(index == selected_index(repo,pins), 'Index changed')
    return result


def verify(opts):
    expected = check_directory(opts.reference)
    files, core, web, deps = plan(expected)
    total = verify_tree(expected,files)
    proof = dict(total=len(files), manifest=PIN, output_digest=total,
                 production_approved=False, scope='assembly')
    if opts.inspect:
        return proof
    site = check_directory(opts.website)
    out = None
    if not opts.check_index:
        out = opts.output.absolute()
        require(out.resolve() == out and expected not in out.parents, 'Output alias or nested reference')
        out.mkdir(exist_ok=False)
    proof.update(scope='worktree' if opts.worktree else 'index', dependencies=len(deps))
    for label, repo, pins in [('source', ROOT, core), ('site', site, web)]:
        proof[label] = inputs(repo,pins,out/label if out else None,working=opts.worktree)
    if not opts.worktree:
        proof['index_matches'] = not any(proof[k]['missing'] or proof[k]['differing'] for k in ('source','site'))
        if opts.check_index or not proof['index_matches']:
            return proof
    local, website, release = out/'source', out/'site', out/'assembled'
    for name, pin in deps.items():
        src = ROOT/name
        require(src.resolve(strict=True)==src, 'Dependency alias')
        write(local,name,checked(src,pin))
    verify_tree(local,{**core,**deps})
    verify_tree(website,web)
    command = [sys.executable,'-I','-B',str(local/BUILD),'--website',str(website),
               '--build',str(check_directory(opts.build)),'--output',str(release)]
    subprocess.run(command, cwd=local, check=True, timeout=480, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    require(verify_tree(release, files) == total, 'Incomplete or differing release')
    proof['equal'] = True
    if not opts.worktree:
        for label, repo, pins in [('source',ROOT,core), ('site',site,web)]:
            require(digest(selected_index(repo,pins)) == proof[label]['index_digest'], 'Index changed during build')
    write(out, 'worktree.json' if opts.worktree else 'checkout.json', json.dumps(proof,sort_keys=True).encode())
    return proof


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    for flag in ('inspect','check-index','worktree'):
        mode.add_argument('--'+flag,action='store_true')
    parser.add_argument('--reference',type=Path,required=True)
    for key in ('website','build','output'):
        parser.add_argument('--'+key,type=Path)
    opts = parser.parse_args()
    require_build = not (opts.inspect or opts.check_index)
    if ((opts.website is None) != opts.inspect or bool(opts.build) != require_build
            or bool(opts.output) != require_build):
        parser.error('Use reference only for inspect, add website for index checks, add build and output for reproduction.')
    try:
        proof = verify(opts)
    except (OSError,ValueError,TypeError,KeyError,IndexError,subprocess.SubprocessError):
        parser.exit(1,'PoPL verification refused. Preserve inputs and any partial result.\n')
    print(json.dumps(proof,sort_keys=True))
    return 0 if proof.get('index_matches',True) else 2


if __name__ == '__main__':
    sys.exit(main())
