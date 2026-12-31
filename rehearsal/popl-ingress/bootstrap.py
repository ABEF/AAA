"""Loader for a reviewed zip passed via stdin in a private transient systemd unit."""
import hashlib
import io
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile
import zipfile


def unpack(root, stream, digest):
    data = stream.read(4*1024*1024+1)
    if len(data) > 4*1024*1024 or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Unreviewed capsule')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if len(archive.infolist()) != 216 or sum(i.file_size for i in archive.infolist()) > 16*1024*1024:
            raise ValueError('Capsule bounds')
        for item in archive.infolist():
            label, name = item.filename.split('/',1)
            if (label not in ('runtime','fixture') or not re.fullmatch(r'[A-Za-z0-9_/-]+\.(py|json|sol)',name)
                    and not re.fullmatch(r'nginx/popl-api-(http|common|locations|prefixed-locations)[.]conf',name)
                    or name.startswith('/') or '//' in name or item.file_size>2*1024*1024):
                raise ValueError('Unexpected member')
            raw = archive.read(item)
            # Fixture imports may need public test helpers. The API reads a
            # distinct runtime tree with no fixture or client entry points.
            for target in (('runtime','combined') if label=='runtime' else ('combined',)):
                path = root/target/name
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open('xb') as f:
                    f.write(raw)
                path.chmod(0o400)


def main():
    if not sys.flags.isolated or os.geteuid()==0 or set(os.listdir('/sys/class/net'))!={'lo'}:
        raise RuntimeError('Private unprivileged interpreter required')
    digest, mode, unit = sys.argv[1:]
    if mode not in ('controls','single','four') or not re.fullmatch('poplv12-[a-f0-9]{10}',unit):
        raise ValueError('Unsupported stage')
    os.environ['LAB_UNIT'] = unit
    with tempfile.TemporaryDirectory(prefix='v12-code-') as name:
        root=Path(name)
        unpack(root,sys.stdin.buffer,digest)
        harness=root/'combined'/'rehearsal'/'v12-backend'
        sys.path[:0]=[str(harness),str(root/'combined')]
        sys.argv=[str(harness/'journey.py'),mode]
        runpy.run_path(sys.argv[0],run_name='__main__')


if __name__ == '__main__':
    main()
