"""Extend the pinned synthetic reader lab with four public Nginx templates and a TLS driver."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = '2e85a7a7561efc46779bcbc33f4cb75e5f227285f3bd89c9b61547df3759bfe9'
TEMPLATES = ('popl-api-http.conf','popl-api-common.conf','popl-api-locations.conf',
             'popl-api-prefixed-locations.conf')


def build(base, out, *, split=False):
    if base.stat().st_size > 4*1024**2:
        raise ValueError('Oversized input')
    raw = base.read_bytes()
    if sha256(raw).hexdigest() != BASE:
        raise ValueError('Use the previously verified 211-member archive')
    output = io.BytesIO()
    files = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for name in archive.namelist():
            body = archive.read(name)
            if name.startswith('runtime/') and (ROOT/name[8:]).read_bytes() != body:
                raise ValueError('Restore matched runtime first')
            if name.endswith('/endure.py'):
                continue
            files[name] = body
    for name in TEMPLATES:
        f = ROOT/'config/nginx'/name
        if f.resolve() != f:
            raise ValueError('Indirect template path')
        files['fixture/nginx/'+name] = f.read_bytes()
    for name in ('edge.py','journey.py'):
        files['fixture/rehearsal/v12-backend/'+name] = (HERE/name).read_bytes()
    if split:
        sys.path.insert(0,str(HERE))
        from listeners import TEMPLATES as locations, routes
        for kind,(name,_) in locations.items():
            files['fixture/nginx/'+name] = routes(kind)
        files['fixture/rehearsal/v12-backend/journey.py'] = (HERE/'split.py').read_bytes()
    with zipfile.ZipFile(output,'w') as archive:
        for name,data in sorted(files.items()):
            if name.endswith('.py'):
                compile(data,name,'exec')
            archive.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    data = output.getvalue()
    if len(files)!=216 or len(data)>4*1024**2:
        raise ValueError('Archive differs')
    index = dict(sha256=sha256(data).hexdigest(), bytes=len(data),base=BASE,
                 files={k:sha256(v).hexdigest() for k,v in sorted(files.items())})
    out.mkdir()
    with (out/'edge.zip').open('xb') as f:
        f.write(data)
    with (out/'manifest.json').open('x') as f:
        json.dump(index,f)
    print(len(files),len(data),index['sha256'])


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--split', action='store_true')
    build(**vars(parser.parse_args()))
