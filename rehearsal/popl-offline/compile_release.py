"""Reproduce the published Solidity input and capture bounded diagnostic Yul trees offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile


MANIFEST = '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
BUILD = '864efd5131b15feaf1373f8f2e3963a398f35b046e8ddb529bb5edb3bd8c2856'
BATCH = 96_000
MIB = 1 << 20


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, pin=None, max_bytes=2*MIB):
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode) and path.resolve(strict=True) == path
            and st.st_size <= max_bytes, 'Unexpected file or size')
    with path.open('rb') as f:
        raw = f.read(max_bytes + 1)
    require(len(raw) == st.st_size and (pin is None or sha(raw) == pin), 'Digest or size mismatch')
    return raw


def encode(obj):
    return json.dumps(obj, separators=(',', ':')).encode()


def write(path, data):
    with path.open('xb') as f:
        f.write(data)


def inputs(tree):
    manifest = json.loads(read(tree/'release/popl.json', MANIFEST))
    loc = tree/'guarded-v12'
    build = json.loads(read(loc/'BUILD.json', BUILD))
    spec = json.loads(read(loc/'compiler-input.json', build['input_sha256']))
    pins = build['compiler_content_sha256']
    require(pins == manifest['compiler']['compiler_content_sha256'] and
            len(pins) == 101 and pins.keys() == spec['sources'].keys(), 'Graph mismatch')
    # Reconstruct the compiler request from the actual assembled files, preserving source order.
    for name in spec['sources']:
        spec['sources'][name] = {'content': read(tree/name, pins[name]).decode()}
    require(sha(encode(spec)) == build['input_sha256'], 'Input reconstruction')
    support = manifest['service_sha256']
    helpers = {}
    for artifact, pin in support.items():
        if not (artifact.startswith('frontend_api/read_batch/') and artifact.endswith('Batch.json')):
            continue
        helper = json.loads(read(tree/artifact, pin))
        source = artifact[:-5]+'.sol'
        require(helper['compiler_sha256'] == build['compiler_sha256'] and helper['source'] == source
                and helper['source_sha256'] == support[source] and helper['deployment_authorized'] is False,
                'Wrong helper identity')
        raw = read(tree/source, support[source])
        helpers[source] = (helper, dict(language='Solidity', sources={source:{'content':raw.decode()}},
                                       settings=helper['settings']))
    require(len(helpers) == 6, 'Helper inventory')
    return build, spec, helpers


def compile_one(exe, pin, request, size):
    read(exe, pin, 128*MIB)
    env = {k:v for k,v in os.environ.items() if k.upper() in
           {'SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PATHEXT','TEMP','TMP','LANG','LC_ALL'}}
    env['PATH'] = str(exe.parent) + os.pathsep + os.defpath
    with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryFile() as output:
        p = subprocess.run([str(exe), '--standard-json', '--no-import-callback'],
                           cwd=temp, env=env, input=encode(request), timeout=600,
                           stdout=output, stderr=subprocess.PIPE)
        require(not p.returncode and not p.stderr and 0 < output.tell() <= size, 'Compiler or output bound')
        output.seek(0)
        data = output.read(size+1)
    read(exe, pin, 128*MIB)
    return data


def chunks(doc):
    group, size = [], 0
    for path, entries in sorted(doc['contracts'].items()):
        for name, contract in sorted(entries.items()):
            length = len(contract['evm']['bytecode']['object']) // 2
            if not length:
                continue
            if group and size + length > BATCH:
                yield group
                group, size = [], 0
            group.append((path, name))
            size += length
    if group:
        yield group


def diagnostics(request, group):
    selection = {}
    for path, name in group:
        selection.setdefault(path,{})[name] = ['irAst','irOptimizedAst','abi',
                                               'evm.bytecode.object','evm.deployedBytecode.object']
    return dict(request, settings=dict(request['settings'], outputSelection=selection))


def record(tree, exe, out):
    build, spec, helpers = inputs(tree)
    require(not out.exists() and out.resolve() == out, 'New private directory required')
    out.mkdir()
    raw = compile_one(exe, build['compiler_sha256'], spec, 32*MIB)
    require(sha(raw) == build['output_sha256'], 'Compiler output changed')
    doc = json.loads(raw)
    require(not any(row['severity']=='error' for row in doc.get('errors',[])), 'Compiler diagnostic')
    write(out/'normal.json',raw)
    print('Exact compiler output',sha(raw),flush=True)
    records = {}
    def capture(label, query):
        body = compile_one(exe,build['compiler_sha256'],query,160*MIB)
        write(out/(label+'.json'),body)
        records[label] = {'input':sha(encode(query)), 'output':sha(body), 'length':len(body)}
        print(label,len(body),flush=True)
    for i, group in enumerate(chunks(doc)):
        capture('group'+str(i), diagnostics(spec,group))
    for path, (_,request) in sorted(helpers.items()):
        query = diagnostics(request, [(path,Path(path).stem)])
        query['settings']['outputSelection'][path][''] = ['ast']
        capture(Path(path).stem,query)
    require(inputs(tree) == (build,spec,helpers),'Inputs changed')
    write(out/'complete.json',encode(records))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('assembly','solc','output'):
        parser.add_argument('--'+param, type=Path, required=True)
    args = parser.parse_args()
    record(args.assembly.resolve(strict=True),args.solc.resolve(strict=True),args.output.absolute())
