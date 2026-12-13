"""Pack only the authenticated release, two lab scripts and a synthetic read fixture."""
from pathlib import Path
import base64
import hashlib
import json
import sys
import zlib

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from keeper import v12_profile


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def build(folder, trusted_fixture, trusted_sources):
    sources=v12_profile.source_hashes()
    raw=(folder/'fixture.json').read_bytes()
    if (len(sources)!=38 or sha(encode(sources))!=trusted_sources or sha(raw)!=trusted_fixture
            or set(json.loads(raw))!={'contracts','sender','stamp','bucket','responses','calldata','logs',
                                      'padded','used','block_gas'}):
        raise ValueError('Unreviewed source or synthetic inputs')
    entries={'fixture.json':raw}
    for path in ('ubuntu.py','replay.py'):
        entries[path]=(Path(__file__).parent/path).read_bytes()
    for path,digest in sources.items():
        content=(ROOT/path).read_bytes()
        if sha(content)!=digest:
            raise ValueError('Release drift')
        entries[path]=content
    body=encode({k:base64.b64encode(v).decode() for k,v in entries.items()})
    payload=zlib.compress(body,9)
    if len(body)>2**21 or len(payload)>2**20 or len(entries)!=41:
        raise ValueError('Package limit')
    return payload


if __name__=='__main__':
    payload=build(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
    print(sha(payload))
