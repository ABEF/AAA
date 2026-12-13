"""Fixed entry point for a disposable systemd-run sandbox. No persistent installation."""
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

if os.name!='posix' or os.geteuid()==0 or {n for i,n in socket.if_nameindex()}!={'lo'}:
    raise SystemExit(60)
os.umask(0o077)
data=sys.stdin.buffer.read(2**20+1)
if len(data)>2**20 or hashlib.sha256(data).hexdigest()!=sys.argv[1]:
    raise SystemExit(61)
decoder=zlib.decompressobj()
body=decoder.decompress(data,2**21+1)
if len(body)>2**21 or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
    raise SystemExit(62)
files=json.loads(body)
if len(files)!=41:
    raise SystemExit(63)
directory=Path(tempfile.mkdtemp(dir='/tmp',prefix='unsigned-'))
for name,encoded in files.items():
    if not re.fullmatch(r'(?:keeper|zzz_ops|scripts)/[A-Za-z0-9_-]+\.py|fixture\.json|ubuntu\.py|replay\.py',name):
        raise SystemExit(64)
    file=directory/name
    file.parent.mkdir(mode=0o700,exist_ok=True)
    with file.open('xb') as f:
        f.write(base64.b64decode(encoded,validate=True))
os.chdir(directory)
if sys.argv[2:] not in ([],['--recovery-only']):
    raise SystemExit(65)
os.execv(sys.executable,[sys.executable,'-I','-B','-S',str(directory/'ubuntu.py'),*sys.argv[2:]])
