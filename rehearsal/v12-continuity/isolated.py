"""Read a pinned 40-file source-only bundle in a disposable Ubuntu network namespace."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import sys
import tempfile
import zlib


def unpack(pin):
    if (os.name!='posix' or os.geteuid()==0 or {n for i,n in socket.if_nameindex()}!={'lo'}):
        raise SystemExit(60)
    data=sys.stdin.buffer.read(2**20+1)
    if len(data)>2**20 or hashlib.sha256(data).hexdigest()!=pin:
        raise SystemExit(61)
    decompressor=zlib.decompressobj()
    raw=decompressor.decompress(data,2**21+1)
    if not decompressor.eof or decompressor.unused_data or len(raw)>2**21:
        raise SystemExit(62)
    entries=json.loads(raw)
    if not isinstance(entries,dict) or len(entries)!=40:
        raise SystemExit(63)
    os.umask(0o077)
    directory=Path(tempfile.mkdtemp(dir='/tmp',prefix='cadence-'))
    job='rehearsal/v12-continuity/cadence.py'
    for name,value in entries.items():
        if (name not in {job,'tests_python/test_keeper_v12_writer.py'}
                and not re.fullmatch(r'(?:keeper|zzz_ops|scripts)/[A-Za-z0-9_-]+\.py',name)):
            raise SystemExit(64)
        path=directory/name
        path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with path.open('xb') as f:
            f.write(base64.b64decode(value,validate=True))
    os.chdir(directory)
    os.execv(sys.executable,[sys.executable,'-I','-S','-B',str(directory/job),'--restart'])


if __name__=='__main__':
    unpack(sys.argv[1])
