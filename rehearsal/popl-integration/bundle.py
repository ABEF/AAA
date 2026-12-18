"""Only admit the offline capsule used by both PoPL integration checks."""
from pathlib import Path
import hashlib
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = 'b178d030cebbba3bd188f5e79e12e598614d88a85318374e3f5821864dbb544f'
SOL = '5002836376d7d36fdc650ad409fff5baf3095d9e7085d784c1edd6deceda15f5'


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def admit(root):
    root = root.resolve(strict=True)
    file = root/'release/popl.json'
    need(sys.flags.isolated and sys.dont_write_bytecode and sha(file) == PIN and
         sha(ROOT/'release/popl.json') == PIN and sha(root/'guarded-v12/compiler-output.json') == SOL,
         'Expected original offline PoPL assembly and isolated Python')
    data = json.loads(file.read_bytes())
    for directory, key in [(root,'service_sha256'), (root/'web/v12','website_sha256')]:
        for name, pin in data[key].items():
            need(sha(directory/name) == pin, 'Capsule mismatch ' + name)
    verify = runpy.run_path(str(ROOT/'rehearsal/v12-keeper/verify.py'))['verify']
    keeper = verify(root, data['keeper_sha256'])
    sys.path[:0] = [str(root), str(ROOT)]
    return dict(release=PIN, compiler_output=SOL, keeper=keeper,
                services=len(data['service_sha256']), browser=len(data['website_sha256']))


def sources(root):
    for name, mod in list(sys.modules.items()):
        if name.split('.')[0] in ('frontend_api','keeper','zzz_ops','indexer') and getattr(mod,'__file__',None):
            need(Path(mod.__file__).resolve().is_relative_to(root.resolve()), 'Mixed service code: '+name)
