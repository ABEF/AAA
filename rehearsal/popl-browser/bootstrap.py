"""Only execute the exact selected, bounded rehearsal in a private transient unit."""
import hashlib
import io
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile


def main():
    digest, size, unit = sys.argv[1:]
    if (not sys.flags.isolated or sys.flags.optimize or os.geteuid()==0
            or set(os.listdir('/sys/class/net')) != {'lo'} or
            not re.fullmatch('poplv12-[a-f0-9]{10}',unit) or not 1<=int(size)<=4194304):
        raise RuntimeError('Invalid lab')
    data = sys.stdin.buffer.read(int(size))
    if len(data)!=int(size) or hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError('Refused package')
    os.environ['LAB_UNIT']=unit
    target=sys.stdout.buffer
    sys.stdout=io.StringIO()
    with tempfile.TemporaryDirectory(prefix='private-preview-') as name:
        root=Path(name)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if len(archive.infolist())>320 or sum(i.file_size for i in archive.infolist())>16*1024**2:
                raise ValueError('Bounds')
            for item in archive.infolist():
                if (not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*[.](?:py|json|sol|conf|html|js|css|svg)', item.filename)
                        or item.file_size>2097152):
                    raise ValueError('Unexpected member')
                p=root/item.filename
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f:
                    f.write(archive.read(item))
                p.chmod(0o400)
        os.chdir(root)
        sys.path[:0]=[str(root/'lab'),str(root)]
        import ubuntu
        ubuntu.run(root,target)


if __name__=='__main__':
    main()
