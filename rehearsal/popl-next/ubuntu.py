"""Linux-only runner. Read one digest-pinned source and synthetic input archive on stdin."""
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import socket
import subprocess
import sys
import tempfile
import zlib

def require(test):
    if not test:
        raise SystemExit(60)


def main():
    require(os.name=='posix' and os.geteuid()!=0 and {k for i,k in socket.if_nameindex()}=={'lo'})
    require(platform.freedesktop_os_release().get('ID')=='ubuntu')
    raw=sys.stdin.buffer.read(2**20+1)
    require(len(raw)<=2**20 and hashlib.sha256(raw).hexdigest()==sys.argv[1])
    dec=zlib.decompressobj()
    files=json.loads(dec.decompress(raw,2**21+1))
    require(dec.eof and not dec.unused_data and isinstance(files,dict) and len(files)==42)
    job='rehearsal/popl-next/competition.py'
    inputs={job,'rehearsal/v12-rotation/rotation.py','rehearsal/v12-keeper/replay.py','fixture.json'}
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir='/tmp',prefix='popl-next-') as name:
        work=Path(name)
        for key,value in files.items():
            require(key in inputs or re.fullmatch(r'(?:keeper|zzz_ops|scripts)/[A-Za-z0-9_-]+\.py',key))
            target=work/key
            target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with target.open('xb') as f:
                f.write(base64.b64decode(value,validate=True))
        result=subprocess.run([sys.executable,'-I','-S','-B',job,'fixture.json'],cwd=work,
                              stdin=subprocess.DEVNULL,capture_output=True,timeout=140,
                              env={'PATH':'/usr/bin:/bin','TMPDIR':str(work)})
        require(result.returncode==0 and not result.stderr and 0<len(result.stdout)<8192)
        print(hashlib.sha256(result.stdout.strip()).hexdigest())


if __name__=='__main__':
    main()
