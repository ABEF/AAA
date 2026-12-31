"""Build or verify the source-only PoPL provider screen offline. Never open an RPC."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
RELEASE = '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
PREVIOUS = 'fc12bfca7087d685f20908de58cfce37ca317d80429a5fb1ebc0d326246899e9'
# The helper decoders import ProjectionError only on invalid replies.
ERROR_PATH = ('frontend_api/service.py','frontend_api/history.py','frontend_api/lifecycle.py',
              'frontend_api/fixed_artwork.py','zzz_ops/log_provenance.py','zzz_ops/position.py',
              'zzz_ops/state.py')
TOOLS = {'rehearsal/v12-provider/screen.py','rehearsal/v12-provider/connection_sample.py'}
PROBE = """
import hashlib,sys
from pathlib import Path
root=Path.cwd()
sys.path[:0]=[str(root/'rehearsal/v12-provider'),str(root)]
import screen,connection_sample
from frontend_api import read_batch,royalty_batch,summary_batch,wallet_http
hashlib.new('ripemd160',b'')
for decoder in (read_batch,royalty_batch,summary_batch):
    if not decoder._creation():
        raise ValueError('Missing helper')
    try:
        decoder._fail('offline refusal')
    except Exception as exc:
        from frontend_api.service import ProjectionError
        if type(exc) is not ProjectionError:
            raise
    else:
        raise ValueError('Refusal missing')
"""


def checked(file, digest):
    if file.is_symlink() or file.resolve()!=file or not file.is_file():
        raise ValueError('Expected regular file within the reviewed tree')
    with file.open('rb') as f:
        data=f.read(1048577)
    if len(data)>1048576 or sha256(data).hexdigest()!=digest:
        raise ValueError('File differs from the reviewed scope')
    return data


def pins():
    previous=json.loads(checked(ROOT/'evidence/v12-integrity-20261213/PROVIDER.json',PREVIOUS))['sha256']
    release=json.loads(checked(ROOT/'release/popl.json',RELEASE))['service_sha256']
    expected={name:(previous if name in TOOLS else release)[name] for name in (*previous,*ERROR_PATH)}
    changed={k for k,v in previous.items() if expected[k]!=v}
    if len(expected)!=27 or changed!={'frontend_api/read_batch.py'}:
        raise ValueError('Reconcile provider screen dependencies')
    return expected


def package(target, *, build=False):
    target=Path(target).absolute()
    if target.resolve()!=target:
        raise ValueError('Use a direct package path')
    expected=pins()
    directories={target}
    files={target/name for name in expected}
    for name in expected:
        directories.update(target/p for p in Path(name).parents)
    if build:
        # Validate all inputs before creating a new output. Never repair in place.
        sources={name:checked(ROOT/name,h) for name,h in expected.items()}
        target.mkdir(mode=0o700)
        for folder in sorted(directories-{target},key=lambda p:len(p.parts)):
            folder.mkdir(mode=0o700)
        for name,data in sources.items():
            with (target/name).open('xb') as f:
                f.write(data)
    for folder in sorted(directories,key=lambda p:len(p.parts)):
        if folder.is_symlink() or folder.resolve()!=folder or not folder.is_dir():
            raise ValueError('Unexpected directory')
        allowed={p.name for p in (directories | files) if p.parent==folder}
        for entry in folder.iterdir():
            if entry.name not in allowed:
                raise ValueError('Unreviewed files in provider package')
    for name,h in expected.items():
        checked(target/name,h)
    # Isolated Python in the verified tree. No site packages or repository imports.
    result=subprocess.run([sys.executable,'-I','-S','-B','-c',PROBE],cwd=target,
                          stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL,timeout=20)
    if result.returncode:
        raise ValueError('Check Python, RIPEMD-160, helper artifacts and refusal dependencies')
    return dict(files=len(expected),release=RELEASE,
                inventory_sha256=sha256(json.dumps(expected,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                offline_helpers=3,offline_refusals=3,provider_qualified=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--build',type=Path,help='Fresh directory under an existing private parent')
    mode.add_argument('--verify',type=Path,help='Verify an existing isolated package')
    args=parser.parse_args()
    try:
        print(json.dumps(package(args.build or args.verify,build=args.build is not None)))
    except (OSError,ValueError,subprocess.TimeoutExpired) as exc:
        parser.error(str(exc) if isinstance(exc,ValueError) else 'Private package operation refused')


if __name__=='__main__':
    main()
