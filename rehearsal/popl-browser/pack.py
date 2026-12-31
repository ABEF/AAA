"""Build a closed lab from the reviewed private routing fixture and a pinned PoPL assembly."""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE='ecdf0def1c7efc3e723ff57827a421098d0d643775fdd3fa7a3616ee605121f3'
RELEASE='31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
# Check the displaced fixture bytes before taking the current assembly's
# versions. Every other runtime member must already match the release.
BASE_RUNTIME={
    'frontend_api/activation.py':'5a60fae14b7cfd67239671ab08f53e7ff170517c0067a8ea526ffa6993d1b4f8',
    'frontend_api/activation_config.py':'b8b01117a5d5dcdfd4670c4ae75fa86595c8ebf8fd681d00f10ba8d4d764ff99',
    'keeper/health.py':'5bfdf6efb3ea0e7941efc42dcdf515ecf6083073002d88b98e19cf93a1c9c203',
    'keeper/monitor.py':'eaf195c27fa428aaec48e60e78e6d8cb3e282a982f2f8d52ee790bb8a321557c',
    'scripts/check-guarded-v12-consumers.py':'6d2ffa44b2dc2b7c022b3d785d85b8f6a06c89d62cafb8fcbc843bd16b812ccd',
    'scripts/reconcile-principal.py':'a1361fc1adeeff1cb2de8502bd753bd619d6f2aee0c87acf0f763bb28aea9def',
    'zzz_ops/management_base.py':'029c275f5ccebd3f542404816618daba8d24836df4dbce5678ef3ad1d1e04b9f',
}
ENTRY_HELPERS=('frontend_api/entry_rpc_batch.py', 'frontend_api/entry_binding_batch.py',
               'frontend_api/read_batch/WalletEntryBatch.sol', 'frontend_api/read_batch/WalletEntryBatch.json')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    if path.resolve()!=path or not path.is_file() or path.stat().st_size>2097152:
        raise ValueError('Refused input')
    return path.read_bytes()


def build(assembly, base, out, *, mixed=False):
    with base.open('rb') as stream:
        source=stream.read(4194305)
    if len(source)>4194304 or sha(source)!=BASE:
        raise ValueError('Use the reviewed private HTTPS fixture')
    manifest=read(assembly/'release/popl.json')
    if sha(manifest)!=RELEASE or read(ROOT/'release/popl.json')!=manifest:
        raise ValueError('Release mismatch')
    release=json.loads(manifest)
    files={}
    def runtime(name):
        body=read(assembly/name)
        if sha(body)!=release['service_sha256'][name] or read(ROOT/name)!=body:
            raise ValueError('Runtime mismatch')
        return body

    with zipfile.ZipFile(io.BytesIO(source)) as archive:
        for member in archive.namelist():
            category, name=member.split('/',1)
            raw=archive.read(member)
            if category=='runtime':
                if sha(raw)!=BASE_RUNTIME.get(name,release['service_sha256'][name]):
                    raise ValueError('Unreviewed runtime change')
                files[name]=runtime(name)
            elif name.startswith('rehearsal/v12-backend/'):
                label=Path(name).name
                if label in ('run.py','edge.py'):
                    files['lab/'+label]=raw
            elif name.startswith('nginx/'):
                files[name]=raw
            elif name.startswith(('profiles/','tests_python/','scripts/')):
                files[name]=raw
            else:
                raise ValueError('Unexpected fixture scope')
    if not BASE_RUNTIME.keys() <= files.keys() or set(ENTRY_HELPERS).intersection(files):
        raise ValueError('Unexpected contribution runtime scope')
    for name in ENTRY_HELPERS:
        files[name]=runtime(name)
    for name in ('preview.py','portfolio.py','wire.py','ubuntu.py','load.py'):
        files['lab/'+name]=read(HERE/name)
    files['lab/listeners.py']=read(HERE.parent/'popl-ingress/listeners.py')
    extra=[]
    if mixed:
        for module in ('supervised.py','supervised_reads.py','joint.py','entry_proof.py'):
            files['lab/'+module]=read(HERE/module)
            extra.append('lab/'+module)
        key='rehearsal/v12-backend/rpc.py'
        files[key]=read(ROOT/key)
        extra.append(key)
    # Only public, imported test modules. Never copy a directory, runtime settings or a database.
    seen=set()
    def scan(name):
        if name in seen:
            return
        seen.add(name)
        for node in ast.walk(ast.parse(files[name])):
            refs=[]
            if isinstance(node,ast.Import):
                refs=[a.name for a in node.names]
            if isinstance(node,ast.ImportFrom) and node.module:
                refs=[node.module]+[node.module+'.'+a.name for a in node.names]
            for ref in refs:
                if not re.fullmatch(r'tests_python[.][a-zA-Z0-9_]+',ref):
                    continue
                key=ref.replace('.','/')+'.py'
                if key not in files and (ROOT/key).is_file():
                    files[key]=read(ROOT/key)
                if key in files:
                    scan(key)
    for key in ('lab/preview.py','lab/portfolio.py',*extra):
        scan(key)
    for key,pin in release['website_sha256'].items():
        name='web/v12/'+key
        raw=read(assembly/name)
        if sha(raw)!=pin:
            raise ValueError('Website mismatch')
        files[name]=raw
    catalog=json.loads(files['web/v12/catalog.js'].split(b'export const catalog = ')[1].strip().rstrip(b';'))
    for token in catalog['bases'][:3]:
        for state in ('dormant','activated','enhanced','singularity'):
            name=f'{token}-{state}.svg'
            path='web/assets/nfts/'+name
            raw=read(assembly/path)
            if sha(raw)!=catalog['images'][name]:
                raise ValueError('Artwork mismatch')
            files[path]=raw
    result=io.BytesIO()
    with zipfile.ZipFile(result,'w') as archive:
        for name,raw in sorted(files.items()):
            if not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*[.](?:py|json|sol|conf|html|js|css|svg)',name):
                raise ValueError('Unexpected name')
            if name.endswith('.py'):
                compile(raw,name,'exec')
            archive.writestr(zipfile.ZipInfo(name),raw,compress_type=zipfile.ZIP_DEFLATED)
    data=result.getvalue()
    if len(files)>320 or sum(map(len,files.values()))>16*1024**2 or len(data)>4194304:
        raise ValueError('Bounds')
    info=dict(sha256=sha(data),size=len(data),base=BASE,release=RELEASE,
              files={k:sha(v) for k,v in sorted(files.items())})
    out.mkdir()
    with (out/'browser.zip').open('xb') as f:
        f.write(data)
    with (out/'manifest.json').open('x') as f:
        json.dump(info,f)
    print(info['sha256'],len(data),len(files))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('assembly','base','out'):
        parser.add_argument(k,type=Path)
    parser.add_argument('--mixed',action='store_true')
    args=parser.parse_args()
    build(args.assembly.resolve(),args.base.resolve(),args.out,mixed=args.mixed)
