"""Create distinct offline Ubuntu inputs. Never transfer an operator configuration."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROVIDER = 'rehearsal/v12-provider/'
RELEASE = '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
BROWSER = '1e96510a4a4888f6909c948c6a2342594f707a985aa710aa0033768ad7cf7e14'
SCREEN = 'd884ce7753f567e22bd05fb40b442a89ecac57cb8b83652cbe619e19764971fe'
# The mixed browser fixture already includes the Entry changes. Its original
# keeper and principal inputs stay distinct from this lab's runtime.
BASE_RUNTIME = {
    'keeper/health.py':'5bfdf6efb3ea0e7941efc42dcdf515ecf6083073002d88b98e19cf93a1c9c203',
    'keeper/monitor.py':'eaf195c27fa428aaec48e60e78e6d8cb3e282a982f2f8d52ee790bb8a321557c',
    'scripts/check-guarded-v12-consumers.py':'6d2ffa44b2dc2b7c022b3d785d85b8f6a06c89d62cafb8fcbc843bd16b812ccd',
    'scripts/reconcile-principal.py':'a1361fc1adeeff1cb2de8502bd753bd619d6f2aee0c87acf0f763bb28aea9def',
    'zzz_ops/management_base.py':'029c275f5ccebd3f542404816618daba8d24836df4dbce5678ef3ad1d1e04b9f',
}


def read(path, pin=None, limit=2097152):
    if path.resolve()!=path or not path.is_file() or path.stat().st_size>limit:
        raise ValueError('Refused input')
    with path.open('rb') as f:
        raw = f.read(limit+1)
    if len(raw)>limit or pin and sha256(raw).hexdigest()!=pin:
        raise ValueError('Review the exact source')
    return raw


def assemble(mode, base, out):
    release = json.loads(read(ROOT/'release/popl.json', RELEASE))
    pins = release['service_sha256']
    files = {}
    if mode=='concurrent':
        with zipfile.ZipFile(io.BytesIO(read(base, BROWSER, 4194304))) as archive:
            for name in archive.namelist():
                if not name.startswith(('nginx/','web/')) and name.endswith(('.py','.json','.sol')):
                    raw = archive.read(name)
                    if name in BASE_RUNTIME:
                        if sha256(raw).hexdigest() != BASE_RUNTIME[name]:
                            raise ValueError('Unreviewed predecessor')
                        files[name] = read(ROOT/name,pins[name])
                    elif name in pins and raw != read(ROOT/name,pins[name]):
                        raise ValueError('Stale runtime')
                    else:
                        files[name] = raw
        if not BASE_RUNTIME.keys() <= files.keys():
            raise ValueError('Missing predecessor runtime')
        for script in ('entry_concurrent.py', 'entry_compare.py', 'entry_tls.py'):
            name = 'lab/'+script
            if name in files:
                raise ValueError('Duplicate driver')
            files[name] = read(HERE/script)
    elif mode in ('provider','entry-live','entry-bindings'):
        read(ROOT/PROVIDER/'screen_package.py', SCREEN)
        sys.path.insert(0,str(ROOT/PROVIDER))
        import screen_package
        for name, pin in screen_package.pins().items():
            if name.endswith('.py') and not name.endswith('connection_sample.py'):
                files[name] = read(base/name,pin)
        for name in ('frontend_api/entry_rpc_batch.py', 'zzz_ops/execution_price.py', 'zzz_ops/tick_math.py'):
            files[name] = read(ROOT/name,pins[name])
        files[PROVIDER+'entry_screen.py'] = read(ROOT/PROVIDER/'entry_screen.py')
        if mode == 'entry-bindings':
            files[PROVIDER+'entry_bindings.py'] = read(ROOT/PROVIDER/'entry_bindings.py')
            for name in ('frontend_api/binding_batch.py', 'frontend_api/entry_binding_batch.py',
                         'frontend_api/read_batch/WalletBindingBatch.sol','frontend_api/read_batch/WalletBindingBatch.json',
                         'frontend_api/read_batch/WalletEntryBatch.sol','frontend_api/read_batch/WalletEntryBatch.json'):
                files[name] = read(ROOT/name,pins[name])
        if mode in ('entry-live','entry-bindings'):
            files[PROVIDER+'entry_live.py'] = read(ROOT/PROVIDER/'entry_live.py')
            name = 'frontend_api/transaction_gas.py'
            files[name] = read(ROOT/name,pins[name])
        else:
            files[PROVIDER+'entry_connection.py'] = read(ROOT/PROVIDER/'entry_connection.py')
    else:
        raise ValueError('Unknown scope')
    for key in ('frontend_api/entry_rpc_batch.py','frontend_api/wallet_rpc_batch.py',
                'zzz_ops/rpc.py','zzz_ops/work_budget.py'):
        if files[key]!=read(ROOT/key,pins[key]):
            raise ValueError('Transport drift')
    if len(files)>320 or sum(map(len,files.values()))>16777216:
        raise ValueError('Source budget')
    stream = io.BytesIO()
    with zipfile.ZipFile(stream,'w') as archive:
        for name,raw in sorted(files.items()):
            if (not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*[.](?:py|json|sol)',name)
                    or len(raw)>2097152):
                raise ValueError('Member scope')
            if name.endswith('.py'):
                compile(raw,name,'exec')
            archive.writestr(zipfile.ZipInfo(name),raw,compress_type=zipfile.ZIP_DEFLATED)
    data = stream.getvalue()
    if len(data)>4194304:
        raise ValueError('Archive budget')
    loader = read(HERE/'entry_lab.py')
    compile(loader,'entry_lab.py','exec')
    out.mkdir()
    with (out/'input.zip').open('xb') as f:
        f.write(data)
    proof = dict(kind=mode, release=RELEASE, bytes=len(data), files=len(files),
                 sha256=sha256(data).hexdigest(), loader=sha256(loader).hexdigest())
    with (out/'inventory.json').open('x') as f:
        json.dump(dict(proof, inputs={k:sha256(v).hexdigest() for k,v in sorted(files.items())}),f)
    print(json.dumps(proof))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('mode', choices=('concurrent','provider','entry-live','entry-bindings'))
    parser.add_argument('base', type=Path)
    parser.add_argument('out', type=Path)
    options = parser.parse_args()
    assemble(options.mode,options.base.absolute(),options.out.absolute())
