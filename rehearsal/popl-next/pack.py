"""Package only the 38 approved keeper sources, three test drivers and one pinned capture."""
from pathlib import Path
import base64, hashlib, json, sys, zlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'v12-keeper'))
from verify import verify
pin='e56d75b5fe036492986aaf85025b90c5828d2f454ea04bf08590b7ba8eebe437'
source=Path(sys.argv[1]).resolve(strict=True)
verify(source,pin)
manifest=json.loads((ROOT/'evidence/v12-keeper-faults-20261214/INDEX.json').read_bytes())['keeper_sources']
def read(p):
    data=p.read_bytes()
    if not 0<len(data)<=1<<20:
        raise ValueError('Input size')
    return data
files={k:read(source/k) for k in manifest}
for k in ('rehearsal/popl-next/competition.py','rehearsal/v12-rotation/rotation.py','rehearsal/v12-keeper/replay.py'):
    files[k]=read(ROOT/k)
files['fixture.json']=read(Path(sys.argv[2]))
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
if digest(files['fixture.json'])!='31e48d57af210573f3e9623ef7a5bbf6fa8f85527c991dad554bc157ce0df6f8' or any(
        digest(files[k])!=v or files[k]!=read(ROOT/k) for k,v in manifest.items()):
    raise ValueError('Source mismatch')
body=json.dumps({k:base64.b64encode(v).decode('ascii') for k,v in files.items()},
                sort_keys=True,separators=(',',':')).encode()
wire=zlib.compress(body,9)
if len(files)!=42 or len(body)>2**21 or len(wire)>2**20:
    raise ValueError('Archive size')
with Path(sys.argv[3]).open('xb') as stream:
    stream.write(wire)
print(json.dumps(dict(bundle=digest(wire),runner=digest(read(HERE/'ubuntu.py')),files=len(files),bytes=len(wire))))
